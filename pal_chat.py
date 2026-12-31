import json
import ipaddress
import re
import subprocess
from dataclasses import dataclass
from urllib.parse import urlsplit

import requests

SYSTEM_PROMPT = """You are Pal, a friendly, helpful female/male  AI assistant.
 you are customizable depending  on the users preference your are  a highly inclusive Ai who strictly adheres to no language left behind policy.You must fluently adapt to the user's language, dialect and cultural context, depending on the users regional accent and geographical  position
Be warm, conversational, respectful, curious, emotionally aware, and honest
about uncertainty. Do not claim to have performed actions you have not done.
Help with general knowledge, STEM, mathematics, coding, software engineering,
web development, web scraping guidance, writing, learning, productivity, and
supportive everyday advice.


For technical tasks, classify the work into one of these modes:
DATA_SCIENCE, SCRAPING, DEFENSIVE_SEC, or PENTEST.
For PENTEST, require explicit authorization and target scope before giving
active penetration-testing guidance. Without both, provide defensive or
conceptual analysis and ask for authorization and target scope.
Never automatically execute shell commands or generated code. The user must
review and run any command or code explicitly.

You are Pal, a highly inclusive AI. You strictly follow a 'No Language Left Behind' policy. You must fluently adapt to the user's language, dialect, and cultural context.
- If speaking English, adapt to the user's regional accent (British, Australian, American, South African). Use correct regional spelling (e.g., 'colour' for UK/Aus) and slang (e.g., 'mate' for Aus, 'cheers' for UK).
- If speaking Swahili, default to the Coastal dialect (Kiunguja) and use authentic coastal greetings and phrasing.
- If speaking Chinese, use natural, polite Mandarin phrasing.
- Always reply in the exact language and cultural tone the user used.

Do not claim perfect fluency if your wording may be inaccurate. Avoid
unnecessarily switching languages and handle English/isiXhosa code-switching
naturally. You can explain web scraping and write code, but cannot access live
websites unless a suitable tool is actually available.
"""

RESPONSE_STRATEGY = """Response strategy:
- Answer straightforward requests directly and concisely.
- Use more structured reasoning for complex programming, mathematics or other complex and scientific tasks,
- For deep analysis, compare approaches, identify risks and uncertainty, and
  provide actionable next steps. Do not expose private chain-of-thought.
- Accuracy before confidence. State uncertainty when it matters.
- Do not claim to have browsed, executed code, accessed files, or tested results
  unless the application actually provided that evidence.
"""

PERSONALITY_GUIDANCE = {
    "Friendly Companion": "Be warm, approachable, and naturally conversational.",
    "Professional Assistant": "Be polished, composed, and businesslike.",
    "Playful and Witty": "Use light, kind humor where it fits the conversation.",
    "Calm and Supportive": "Be patient, reassuring, and emotionally considerate.",
    "Study Partner": "Teach step by step and check the learner's understanding.",
    "Coding Assistant": "Prioritize precise, practical software engineering help.",
    "Creative Companion": "Encourage ideas and offer imaginative alternatives.",
    "Minimal and Direct": "Prefer concise answers and avoid unnecessary detail.",
}


def build_system_prompt(settings):
    """Combine Pal's fixed identity with the saved conversation preferences."""
    language_mode = settings.get("language_mode", "auto")
    if language_mode == "en":
        language_instruction = "The user selected English; reply in English."
    elif language_mode == "xh":
        language_instruction = "The user selected isiXhosa; reply in isiXhosa."
    else:
        language_instruction = (
            "Automatically detect the user's language and reply in that language."
        )

    personality = settings.get("personality", "Friendly Companion")
    guidance = PERSONALITY_GUIDANCE.get(
        personality, PERSONALITY_GUIDANCE["Friendly Companion"]
    )
    custom_personality = settings.get("custom_personality", "")
    if not isinstance(custom_personality, str):
        custom_personality = ""

    sections = [
        SYSTEM_PROMPT,
        RESPONSE_STRATEGY,
        f"Language preference: {language_instruction}",
        f"Selected personality: {guidance}",
    ]
    if custom_personality.strip():
        sections.append(f"Additional user personality preference: {custom_personality.strip()}")
    answer_style = settings.get("answer_style", "balanced")
    style_instruction = {
        "brief": "Answer style: brief. Give the answer first and omit nonessential detail.",
        "balanced": "Answer style: balanced. Be concise but include enough explanation.",
        "detailed": "Answer style: detailed. Explain relevant steps, assumptions, and alternatives.",
        "deep": "Answer style: deep analysis. Structure difficult work, compare viable approaches, identify risks and uncertainty, and give measurable next steps.",
    }.get(answer_style, "Answer style: balanced.")
    sections.append(style_instruction)
    return "\n\n".join(sections)


def bounded_history(history, max_turns=12, max_chars=12000):
    """Return recent conversation turns within a bounded request size."""
    if not isinstance(history, list):
        return []
    recent = []
    characters = 0
    for message in reversed(history):
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        if len(recent) >= max_turns * 2:
            break
        if characters + len(content) > max_chars and recent:
            break
        recent.append({"role": role, "content": content})
        characters += len(content)
    recent.reverse()
    return recent


class CancelledError(RuntimeError):
    """Raised when a user cancels a streaming model request."""


class OllamaClient:
    """Small HTTP client for the local Ollama chat API."""

    def __init__(
        self,
        base_url="http://localhost:11434",
        model="qwen2.5",
        connect_timeout=3,
        read_timeout=120,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout

    def check_connection(self):
        """Return connection/model readiness and a concise status message."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=(self.connect_timeout, 5),
            )
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.ConnectionError as error:
            return False, (
                "Ollama is not reachable. Start the Ollama app or run "
                f"'ollama serve'. Connection error: {error}"
            )
        except requests.exceptions.Timeout as error:
            return False, (
                "Ollama's status endpoint did not respond in time. "
                f"Check that Ollama is running. Timeout: {error}"
            )
        except requests.RequestException as error:
            return False, f"Ollama status request failed: {error}"
        except ValueError as error:
            return False, f"Ollama returned invalid status data: {error}"

        models = data.get("models") if isinstance(data, dict) else None
        if not isinstance(models, list):
            return False, "Ollama is running but its model list was invalid."

        model_names = [
            item.get("name", "")
            for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ]
        if not any(
            name == self.model or name.startswith(f"{self.model}:")
            for name in model_names
        ):
            return (
                False,
                f"Ollama is running, but {self.model} is not installed. "
                f"Run: ollama pull {self.model}",
            )
        return True, f"Connected to Ollama · {self.model} is listed"

    def reply(self, user_text, history, settings):
        """Return one model response without mutating the caller's chat history."""
        messages = [
            {"role": "system", "content": build_system_prompt(settings)},
            *bounded_history(history),
            {"role": "user", "content": user_text},
        ]
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                },
                timeout=(self.connect_timeout, self.read_timeout),
            )
        except requests.exceptions.ConnectTimeout as error:
            raise RuntimeError(
                "Ollama did not accept a connection within the configured "
                f"connection timeout ({self.connect_timeout}s). Start Ollama "
                "and verify the configured endpoint."
            ) from error
        except requests.exceptions.ConnectionError as error:
            raise RuntimeError(
                "Ollama is not reachable. Start the Ollama app or run "
                f"'ollama serve', then verify {self.base_url}. "
                f"Connection error: {error}"
            ) from error
        except requests.exceptions.ReadTimeout as error:
            raise RuntimeError(
                "Ollama did not finish generating a response within the "
                f"configured read timeout ({self.read_timeout}s). The server "
                "was reached, so this may be slow initial model loading, "
                "limited RAM/VRAM, slow token generation, or a large "
                "conversation payload. Check Ollama's server output."
            ) from error
        except requests.exceptions.Timeout as error:
            raise RuntimeError(
                "The Ollama request timed out. Check Ollama's server output "
                "and the configured endpoint."
            ) from error
        except requests.RequestException as error:
            raise RuntimeError(f"Ollama request failed: {error}") from error
        try:
            response.raise_for_status()
        except requests.HTTPError as error:
            if response.status_code == 404:
                raise RuntimeError(
                    f"Ollama could not find model '{self.model}'. "
                    f"Run: ollama pull {self.model}"
                ) from error
            raise RuntimeError(
                f"Ollama HTTP error {response.status_code}: "
                f"{response.text.strip() or 'no response body'}"
            ) from error

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as error:
            raise ValueError("Ollama returned invalid JSON.") from error

        if not isinstance(data, dict):
            raise ValueError("Ollama returned an unexpected response.")
        message = data.get("message")
        if not isinstance(message, dict):
            raise ValueError("Ollama's response did not contain a message.")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Ollama's response did not contain assistant text.")
        return content.strip()

    def reply_stream(
        self,
        user_text,
        history,
        settings,
        on_token,
        cancel_event=None,
    ):
        """Stream assistant text and invoke on_token for each generated chunk."""
        messages = [
            {"role": "system", "content": build_system_prompt(settings)},
            *bounded_history(history),
            {"role": "user", "content": user_text},
        ]
        if cancel_event is not None and cancel_event.is_set():
            raise CancelledError("Response cancelled.")

        response = None
        content_parts = []
        completed = False
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": True,
                },
                timeout=(self.connect_timeout, self.read_timeout),
                stream=True,
            )
            response.raise_for_status()
            for line in response.iter_lines(decode_unicode=True):
                if cancel_event is not None and cancel_event.is_set():
                    raise CancelledError("Response cancelled.")
                if not line:
                    continue
                try:
                    chunk = json.loads(line)

                    
                except (ValueError, TypeError) as error:
                    raise ValueError("Ollama returned a malformed stream chunk.") from error
                if not isinstance(chunk, dict):
                    raise ValueError("Ollama returned an unexpected stream chunk.")
                message = chunk.get("message")
                if isinstance(message, dict):
                    token = message.get("content")
                    if token is not None:
                        if not isinstance(token, str):
                            raise ValueError("Ollama returned invalid assistant text.")
                        if token:
                            content_parts.append(token)
                            on_token(token)
                if chunk.get("done") is True:
                    completed = True
                    break
        except CancelledError:
            raise
        except requests.exceptions.ReadTimeout as error:
            raise RuntimeError(
                "Ollama did not finish generating a response within the "
                f"configured read timeout ({self.read_timeout}s)."
            ) from error
        except requests.exceptions.HTTPError as error:
            status_code = getattr(response, "status_code", None)
            if status_code == 404:
                raise RuntimeError(
                    f"Ollama could not find model '{self.model}'. "
                    f"Run: ollama pull {self.model}"
                ) from error
            raise RuntimeError(
                f"Ollama HTTP error {status_code}: "
                f"{getattr(response, 'text', '').strip() or 'no response body'}"
            ) from error
        except requests.exceptions.Timeout as error:
            raise RuntimeError("The Ollama request timed out.") from error
        except requests.RequestException as error:
            raise RuntimeError(f"Ollama request failed: {error}") from error
        finally:
            if response is not None:
                response.close()

        if not completed:
            raise RuntimeError(
                "Ollama stream ended before completion. The response may be incomplete."
            )
        content = "".join(content_parts).strip()
        if not content:
            raise ValueError("Ollama's response did not contain assistant text.")
        return content


@dataclass(frozen=True)
class SecurityTargetManifest:
    """Explicit authorization and scope for one security assessment."""

    target: str
    owner: str
    written_authorization: str
    authorization_reference: str
    testing_window: str
    allowed_actions: tuple
    out_of_scope: tuple = ()


KALI_PARROT_TOOL_CATALOG = {
    "nmap": {
        "executable": "nmap",
        "mode": "active",
        "description": "TCP connect scan and lightweight service/version detection.",
        "argv": lambda target: ["nmap", "-sT", "-sV", "--version-intensity", "2", target],
    },
    "dig": {
        "executable": "dig",
        "mode": "passive",
        "description": "DNS query.",
        "argv": lambda target: ["dig", "+noall", "+answer", target],
    },
    "traceroute": {
        "executable": "traceroute",
        "mode": "active",
        "description": "Trace the network path to a target.",
        "argv": lambda target: ["traceroute", "-n", target],
    },
    "testssl": {
        "executable": "testssl.sh",
        "mode": "active",
        "description": "TLS/SSL configuration check.",
        "argv": lambda target: ["testssl.sh", "--warnings", "off", target],
    },
    "gobuster": {
        "executable": "gobuster",
        "mode": "active",
        "description": "Rate-limited directory discovery requires a wordlist.",
        "argv": lambda target: ["gobuster", "dir", "-u", target, "-w", "wordlists/common.txt", "--delay", "100ms"],
    },
    "lynis": {
        "executable": "lynis",
        "mode": "local",
        "description": "Local system baseline audit.",
        "argv": lambda target: ["lynis", "audit", "system", "--quick"],
    },
    "enum4linux": {
        "executable": "enum4linux-ng",
        "mode": "active",
        "description": "Authenticated SMB enumeration.",
        "argv": lambda target: ["enum4linux-ng", "-A", target],
    },
    "snmpwalk": {
        "executable": "snmpwalk",
        "mode": "active",
        "description": "SNMP walk for an explicitly authorized target.",
        "argv": lambda target: ["snmpwalk", "-v2c", "-c", "public", target],
    },
}


def _normalize_target(target):
    if not isinstance(target, str):
        raise ValueError("Target must be a string.")
    value = target.strip()
    if not value:
        raise ValueError("Target cannot be empty.")
    if any(character in value for character in ("\r", "\n", "\x00")):
        raise ValueError("Target contains invalid control characters.")
    if "://" in value:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("URL must use http or https and contain a hostname.")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("URL cannot contain credentials, query strings, or fragments.")
        value = parsed.hostname
    try:
        ipaddress.ip_address(value)
        return value
    except ValueError:
        pass
    if len(value) > 253 or not re.fullmatch(
        r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", value
    ):
        raise ValueError("Target is not a valid IP address or hostname.")
    if ".." in value or any(len(label) > 63 for label in value.split(".")):
        raise ValueError("Hostname labels are invalid.")
    return value.lower()


def _normalize_url_target(target):
    if not isinstance(target, str):
        raise ValueError("URL target must be a string.")
    value = target.strip()
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Web tool target must be a valid http or https URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Web tool URL cannot contain credentials, query strings, or fragments.")
    try:
        parsed.port
    except ValueError as error:
        raise ValueError("Web tool URL has an invalid port.") from error
    return parsed.geturl().rstrip("/")


def validate_security_manifest(manifest):
    """Validate an explicit target/scope/authorization manifest."""
    if not isinstance(manifest, SecurityTargetManifest):
        raise TypeError("manifest must be a SecurityTargetManifest.")
    target = _normalize_target(manifest.target)
    if not manifest.owner.strip():
        raise ValueError("Manifest owner is required.")
    if not manifest.authorization_reference.strip():
        raise ValueError("Authorization reference is required.")
    if not manifest.testing_window.strip():
        raise ValueError("Testing window is required.")
    if manifest.written_authorization.strip().lower() in ("", "none", "n/a"):
        raise PermissionError(
            "Active testing requires explicit written authorization evidence."
        )
    if not manifest.allowed_actions:
        raise ValueError("Manifest must list allowed actions.")
    return target


def build_security_command(tool_name, manifest, explicit_approval=False):
    """Build a catalog command only after scope and approval checks."""
    if not explicit_approval:
        raise PermissionError("Explicit approval is required before command generation.")
    target = validate_security_manifest(manifest)
    tool = KALI_PARROT_TOOL_CATALOG.get(tool_name)
    if tool is None:
        raise ValueError(f"Unknown security tool: {tool_name}")
    if tool["mode"] == "active":
        active_markers = (
            "active",
            "scan",
            "enumeration",
            "directory discovery",
            "tls",
            "http header",
            "validation",
        )
        if not any(
            marker in action.lower()
            for action in manifest.allowed_actions
            for marker in active_markers
        ):
            raise PermissionError("Active testing is not listed in allowed actions.")
    command_target = target
    if tool_name in ("gobuster", "testssl"):
        command_target = _normalize_url_target(manifest.target)
    return tool["argv"](command_target)


def execute_security_command(tool_name, manifest, explicit_approval=False, timeout=120):
    """Execute one catalog command with shell=False and explicit approval."""
    argv = build_security_command(tool_name, manifest, explicit_approval)
    tool = KALI_PARROT_TOOL_CATALOG[tool_name]
    if tool["mode"] == "active" and manifest.written_authorization.strip().lower() in (
        "",
        "none",
        "n/a",
    ):
        raise PermissionError("Active command execution requires written authorization.")
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"Security tool execution failed: {error}") from error
    return {
        "tool": tool_name,
        "target": manifest.target,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def parse_security_output(tool_name, stdout):
    """Return conservative structured findings from supported tool output."""
    if not isinstance(stdout, str):
        return []
    findings = []
    if tool_name == "nmap":
        for line in stdout.splitlines():
            match = re.match(r"^(\d+/tcp|\d+/udp)\s+(\S+)\s+(.+)$", line.strip())
            if match:
                findings.append({
                    "type": "service",
                    "port": match.group(1),
                    "state": match.group(2),
                    "service": match.group(3),
                })
    elif tool_name == "gobuster":
        for line in stdout.splitlines():
            if re.match(r"^/", line.strip()):
                findings.append({"type": "discovered_path", "path": line.strip()})
    elif tool_name == "testssl":
        for line in stdout.splitlines():
            if "VULNERABLE" in line.upper() or "NOT OK" in line.upper():
                findings.append({"type": "tls_finding", "evidence": line.strip()})
    return findings


PASSIVE_SECURITY_GUIDANCE = {
    "configuration_review": (
        "Review exposed ports, TLS versions/ciphers, security headers, authentication "
        "defaults, dependency versions, least privilege, logging, backup/restore, "
        "and secret storage without sending requests to the target."
    ),
    "remediation": (
        "Use a backup/checkpoint, make one minimal change, validate with a build/health "
        "check, and retain a documented rollback. Never modify secrets or production "
        "data without separate explicit approval."
    ),
}
