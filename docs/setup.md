# Setup and Connection

Install Python 3.11 or later and [official Android Platform Tools](https://developer.android.com/tools/releases/platform-tools). Put `adb` on your PATH. Run `adb version` to verify the installation.

Follow the [README installation commands](../README.md#install-and-start) to create a virtual environment, install the package, and start `tcl-tv-debloat`. On Windows, you can run `.venv\Scripts\tcl-tv-debloat.exe` directly without activating the environment.

If you want a coding agent to run the terminal commands, use [the agent prompt](agent-guide.md#copy-this-prompt). You must still approve debugging on the TV and approve each change.

## Authorize the TV

Keep the TV awake. Connect the TV and your computer to the same local network with Wi-Fi or Ethernet.

1. Open **Settings → System → About** on the TV. Older Android TVs can use **Device Preferences → About**.
2. Select **Android TV OS build** and press OK seven times until the developer message appears.
3. Open **System → Developer options**.
4. Turn on **USB debugging** or the ADB debugging option that your firmware provides.
5. Find the TV IP address in **System → About → Status** or in network settings. You can also use **Find on network** in the app or `tcl-tv-debloat discover`.
6. Enter the TV IP address and ADB port in the app, then connect.
7. Accept **Allow USB debugging?** on the TV.
8. Refresh devices in the app and select the authorized device.

TCL's [official settings walkthrough](https://support.tcl.com/us-googletv-common-questions/tcl-google-tv-walkthrough-settings) shows the System, About, and Status menus. Menu names vary by model. Android's [official TV device instructions](https://developer.android.com/training/tv/get-started/create#run-on-a-real-device) describe developer options and debugging. These guides do not prove that every TCL firmware supports network ADB.

When network ADB is available, enter a numeric IP address and connection port, such as `192.168.1.100:5555`. The tool also supports bracketed IPv6 addresses. An Ethernet or Wi-Fi connection does not guarantee that ADB is available. Do not assume that every model uses port 5555.

When the TV requires wireless pairing, enter the pairing address, pairing port, and six-digit code. Then connect to the separate connection port. The tool sends pairing codes through stdin and does not save them. USB connections work only when the TV supports an ADB device connection. A standard TV USB host port does not always support ADB.

If ADB reports `unauthorized`, wake the TV and accept the prompt. If no prompt appears, check the TV debugging setting. You cannot scan an `offline` device. Connection and standard scans make no changes to packages or settings.

## Analysis Options

The **Connect** screen folds tool details when ADB is ready. Open **Tools & scan type**, then **Optional tools for deep analysis** to view REA, Node.js, Java, and JADX status. Missing deep-analysis tools do not block standard scans. The app does not install external tools.

- **Needs configuration:** No path is configured in this app. This does not prove that the tool is absent.
- **Path not found:** The configured file does not exist.
- **Check failed:** The probe failed or the tool version is incompatible.

An agent REA MCP setup does not configure this app. Set the environment variables from [deep analysis](deep-analysis.md) in the terminal that starts the app, then restart the app. **Recheck tools** detects newly installed files, but it does not read environment variables from another terminal.

The tool stores private sessions, journals, custom profiles, and evidence in `~/.tcl-tv-debloat/`. The local server binds only to `127.0.0.1`. It opens a launch URL with a session token in the URL fragment. Keep the launch URL private. Each launch creates a new token while saved history stays on disk.

## TCL References

TCL's [Spanish P6K product page](https://www.tcl.com/es/es/tvs/p6k) describes the Google TV model family. The [55P6K regional support page](https://www.tcl.com/es/es/support-tv/model-tv/55p6k) provides model support links.

TCL's [settings guide](https://support.tcl.com/en_US/us-googletv-setup-configuration/tcl-google-tv-settings-and-user-manual-guide) is based on X11L and notes variation by model, region, and software. Its menus are references, not a P6K compatibility list. Android's [ADB documentation](https://developer.android.com/tools/adb) explains device authorization and debugging connections.
