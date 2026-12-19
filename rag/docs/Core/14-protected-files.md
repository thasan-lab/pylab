# Protected Files

Files and patterns that coding agents must never modify. These are enforced via a `PreToolUse` hook on `Edit` and `Write` tools.

## CRITICAL — Block outright

| Pattern | Reason |
|---|---|
| `**/Migrations/*.cs` | EF Core migration history — modifying breaks DB deployment |
| `**/Migrations/*ModelSnapshot.cs` | Auto-generated snapshot — overwritten on next migration |
| `**/appsettings.prod.json` | Production secrets |
| `**/appsettings.test.json` | Test environment credentials |
| `**/*.g.cs` | Compiler-generated — changes are overwritten on next build |
| `**/*.Designer.cs` | Tooling-generated — changes are overwritten on next scaffold |

## HIGH — Require explicit human confirmation

| Pattern | Reason |
|---|---|
| `.gitignore`, `.gitattributes` | Controls what gets committed — changes can leak secrets |
| `**/Dockerfile` | Container build environment — affects all deployed instances |
| `**/compose.yaml` | Infrastructure topology — affects all environments |
| `DockerCompose/**/*.sh` | DB restore and startup scripts — silent breakage is dangerous |
| `DockerCompose/**/*.bat` | Windows startup/teardown scripts |
| `Infrastructure/**/*.sh` | Kafka/infra orchestration scripts |
| `Infrastructure/**/*.yaml` | Kafka/infra definitions |
| `*.sln` | Solution structure — rarely needs manual edits |
| `.github/workflows/**` | CI/CD pipeline definitions |
| `.github/pull_request_template.md` | Team process definition |
| `.claude/settings.json` | Agent harness configuration |
| `.claude/settings.local.json` | Agent harness local overrides |

## Hook Implementation

Add a `PreToolUse` hook to `.claude/settings.json` that runs a guard script on every `Edit` / `Write` / `MultiEdit` call:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "node .claude/hooks/check-protected-files.js \"$CLAUDE_TOOL_INPUT_FILE_PATH\""
          }
        ]
      }
    ]
  }
}
```

The guard script (`.claude/hooks/check-protected-files.js`) tests the target path against the patterns above and exits `1` with a clear error message to block the tool call, or exits `0` to allow it.
