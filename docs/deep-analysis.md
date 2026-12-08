# Optional REA Deep Analysis

Deep analysis inspects readable Android APK files locally. It adds manifest permissions, components, and selected reviewed methods to the inventory. Deep analysis takes longer than a standard ADB scan. Static code inspection cannot prove actual network transmission.

You can scan, preview, apply, and restore without REA. No AI API key, coding agent, or Ghidra installation is required.

Installing the REA plugin or MCP server in a coding agent does not configure this app. This app starts REA directly and reads environment variables from the terminal that started it. Open **Optional tools for deep analysis** in Step 1 to view dependency checks and configuration commands. **Needs configuration** is different from a missing installation.

## Required Tools

| Dependency | Purpose |
| --- | --- |
| ADB | Reads APK paths and pulls readable packages from the TV |
| Node.js + installed REA | Runs the REA dispatcher |
| Full JDK 17+ with `jdk.compiler` | Loads the engine and compiles its metadata bridge |
| JADX headless provider JAR | Decodes Android packages and selected methods |

Follow [REA's official Android analysis instructions](https://github.com/morluto/rea/blob/main/docs/android-analysis.md). The tested local provider is [jadx-headless-mcp 0.7.1](https://github.com/1013503897/jadx-headless-mcp/releases/tag/v0.7.1) (`jadx-headless-mcp-0.7.1-all.jar`). Review external licenses separately.

To install REA locally, run `npm install --prefix /your/tools/rea rea-agents@6.3.0`. This app does not run `npm` or download external tools. Set the environment variables in your terminal before starting the app.

On macOS or Linux:

```sh
export REA_CLI_PATH=/your/tools/rea/node_modules/rea-agents/scripts/rea.mjs
export JAVA_HOME=/absolute/path/to/existing/jdk
export REA_JADX_MCP_JAR=/absolute/path/jadx-headless-mcp-0.7.1-all.jar
tcl-tv-debloat doctor
tcl-tv-debloat
```

On Windows PowerShell:

```powershell
$env:REA_CLI_PATH = 'C:\tools\rea\node_modules\rea-agents\scripts\rea.mjs'
$env:JAVA_HOME = 'C:\tools\jdk-21'
$env:REA_JADX_MCP_JAR = 'C:\tools\jadx-headless-mcp-0.7.1-all.jar'
tcl-tv-debloat doctor
```

The app checks the installed REA package's Node engine range. REA 6.3.0 requires `^22.19.0 || ^24.11.0 || >=26.0.0`. Unsupported range syntax marks the check unavailable. The app does not run Windows `.cmd` shims through a shell.

## Configured Versus Verified

1. Set the environment variables in your terminal.
2. Stop any running instance of `tcl-tv-debloat`.
3. Start `tcl-tv-debloat` again from that same terminal.

Restarting creates a new launch URL token while keeping saved sessions and journals. **Recheck tools** does not import environment variables from another terminal.

The app checks REA metadata, the Java `jdk.compiler` module, and the provider JAR. **Configured** means the prerequisites look valid. **Execution verified** appears only after a valid APK inspection whose artifact hash, engine hash, and manifest identity match the request. Refer to [compatibility and evidence](compatibility.md) for analysis limits.

Deep scans save the standard inventory before inspecting APKs. Each package records complete, failed, or limited coverage and diagnostics. Cancellation stops the REA child process. A forced stop can leave temporary REA files. Private evidence stays in your data directory and binds the APK hash, REA version, provider JAR hash, and request.

Only exact reviewed artifact selectors run class or method decompilation. Unknown code never grants disable eligibility. Split APK sets inspect only the base APK. Inaccessible overlays record failed deep coverage. Deep analysis never executes an APK or changes its permissions.
