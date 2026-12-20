# Tuya RTSP Bridge (HaCStudio) — Home Assistant add-on

Turn Tuya / Smart Life cameras into plain RTSP for Frigate, go2rtc, Agent DVR.

Maintained by [HaCStudio](https://github.com/HaCStudio/tuya-rtsp-bridge), based on the [original Tuya RTSP Bridge](https://github.com/DanEng1982/tuya-rtsp-bridge) by DanEng1982.

## Install (Add-on store)

1. **Settings → Add-ons → Add-on store → ⋮ → Repositories**
2. Add `https://github.com/HaCStudio/tuya-rtsp-bridge`
3. **⋮ → Check for updates**
4. Install **Tuya RTSP Bridge (HaCStudio)** → **Start**
5. Click **Open Web UI** in Home Assistant → **Create QR** → scan & confirm in Smart Life
6. Frigate / go2rtc:
   ```
   rtsp://<ha-host>:8554/<CameraName>/hd
   ```

## Security

- The web UI and management API are available through authenticated Home Assistant Ingress only. Direct requests to port 8787 are rejected; use **Open Web UI** or the sidebar.
- The RTSP endpoint on port 8554 is unchanged and does not require authentication. Use a trusted LAN or firewall rules; never forward this port to the internet.
- Home Assistant's default AppArmor protection remains enabled. Host networking is retained for camera connectivity.

## Requirements

- **host_network: true** (already set) — cameras need LAN WebRTC/UDP and PTZ TCP 6668
- Do **not** also enable the official Tuya cloud integration for the same cams (it steals the live session)

## Empty camera list after sign-in

**Restart is not enough.** On the add-on page: **Stop → Rebuild** (or Uninstall + Install). Version must be **1.2.6+**. Then Sign out → Create QR → confirm → **Refresh cameras**.

Do not paste login JSON into GitHub.

## Local copy (optional)

If you prefer a local add-on instead of the store:

```
/addons/tuya_rtsp_bridge
```

Clone the repo and symlink `homeassistant/tuya_rtsp_bridge` there, then **Check for updates**.
