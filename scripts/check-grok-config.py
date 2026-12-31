"""Print only MCP variable names from one Grok config, e.g. ?CONTEXT7_API_KEY."""

import re
import sys

try:
    import tomllib
except ImportError:
    # The shell checker can still compare the hooks without a TOML reader.
    raise SystemExit(3)


# Match Grok substitutions only. Leave shell expressions like ${DIR%/} alone.
NAME = r"[A-Za-z_][A-Za-z0-9_]*"
REFERENCE = re.compile(r"\$\{(" + NAME + r")(:-[^}]*)?\}")


def validate_server(server):
    """Check even disabled servers before collecting any names.

    Count transport fields by presence so a blank command beside a URL fails.
    A bearer name must be valid even when a token file takes precedence.
    """
    if not isinstance(server, dict):
        raise TypeError
    transport = [server[key] for key in ("command", "url") if key in server]
    if len(transport) != 1 or not isinstance(transport[0], str) or not transport[0].strip():
        raise ValueError
    if not isinstance(server.get("enabled", True), bool):
        raise TypeError
    args = server.get("args", [])
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        raise TypeError
    for key in ("env", "headers"):
        table = server.get(key, {})
        if not isinstance(table, dict) or not all(isinstance(v, str) for v in table.values()):
            raise TypeError
    if "bearer_token_env_var" in server and not re.fullmatch(NAME, server["bearer_token_env_var"]):
        raise ValueError


def references(value):
    """Walk values only, including arrays of tables, without running helpers.

    For example, ["${TOOLS}/mint"] yields ("TOOLS", "").
    """
    if isinstance(value, str):
        yield from REFERENCE.findall(value)
    elif isinstance(value, (dict, list)):
        for child in value.values() if isinstance(value, dict) else value:
            yield from references(child)


def local_mcp_variables(config):
    """Deduplicate required names across all enabled servers.

    Only the public Context7 placeholder can produce an optional name. Defer
    that decision until every required use, e.g. a bearer name, is known.
    """
    servers = config.get("mcp_servers", {})
    disabled = config.get("disabled_mcp_servers", [])
    if not isinstance(servers, dict) or not isinstance(disabled, list) or not all(
            isinstance(name, str) for name in disabled):
        raise TypeError

    required = set()
    optional = set()
    for name, server in servers.items():
        validate_server(server)
        if not server.get("enabled", True) or name in disabled:
            continue
        if "bearer_token_env_var" in server and "bearer_token_file" not in server:
            required.add(server["bearer_token_env_var"])
        for variable, default in references(server):
            if not default:
                required.add(variable)
            elif name == "context7" and variable == "CONTEXT7_API_KEY" and default == ":-":
                optional.add(variable)
    return sorted(required) + ["?" + name for name in sorted(optional - required)]


if __name__ == "__main__":
    # Finish parsing before printing so an invalid later entry leaks no text.
    try:
        path, = sys.argv[1:]
        with open(path, "rb") as source:
            names = local_mcp_variables(tomllib.load(source))
    except (OSError, TypeError, ValueError, RecursionError):
        raise SystemExit(1)
    for name in names:
        print(name)
