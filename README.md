# ASUSTOR AS6510T TrueNAS front-panel app

This is a TrueNAS Custom App for the ASUSTOR AS6510T front panel.

It provides:

- The hardware blink engine for the status LED is disabled after the controller reaches readiness.
- A two-line LCD status display.
- LCD power timeout after 30 seconds.
- LCD wake on any LCD button event.
- TrueNAS API-backed disk inventory and alert monitoring.
- Red disk alert LEDs for TrueNAS-reported disk faults.

## Important security note

The container is privileged because the AS6510T front LEDs use legacy I/O ports. It connects to the TrueNAS WebSocket API for disk and alert state, so it no longer runs `smartctl` itself. This still gives the container broad access to the host hardware; only build and run this image from source that you trust.

## Build

The TrueNAS Apps service must be configured first. Build the image on the NAS or in a compatible Linux Docker environment:

```sh
docker build -t asustor-frontpanel:0.1.17 .
```
The app YAML is `compose.yaml`. Set `TRUENAS_API_USERNAME` and `TRUENAS_API_KEY` to a TrueNAS API key before installing. The key must be able to read `disk.query` and `alert.list`. In TrueNAS 27, the app uses the JSON-RPC WebSocket endpoint `/api/current`.

## Disk-to-bay mapping

When `BAY_DEVICE_MAP` is omitted, the app auto-discovers populated bays using the AS6510T physical-bay PCI/ATA map (left-to-right, top-to-bottom):

| Physical Bay | PCI / ATA Path |
|---|---|
| Bay 1 (Row 1 Left) | `/host-dev/disk/by-path/pci-0000:0a:00.0-ata-2` |
| Bay 2 (Row 1 Right) | `/host-dev/disk/by-path/pci-0000:0a:00.0-ata-1` |
| Bay 3 (Row 2 Left) | `/host-dev/disk/by-path/pci-0000:00:14.0-ata-3` |
| Bay 4 (Row 2 Right) | `/host-dev/disk/by-path/pci-0000:07:00.0-ata-2` |
| Bay 5 (Row 3 Left) | `/host-dev/disk/by-path/pci-0000:00:14.0-ata-4` |
| Bay 6 (Row 3 Right) | `/host-dev/disk/by-path/pci-0000:07:00.0-ata-1` |
| Bay 7 (Row 4 Left) | `/host-dev/disk/by-path/pci-0000:09:00.0-ata-2` |
| Bay 8 (Row 4 Right) | `/host-dev/disk/by-path/pci-0000:08:00.0-ata-2` |
| Bay 9 (Row 5 Left) | `/host-dev/disk/by-path/pci-0000:09:00.0-ata-1` |
| Bay 10 (Row 5 Right) | `/host-dev/disk/by-path/pci-0000:08:00.0-ata-1` |

Linux `/dev/sdX` device names are not a permanent physical-slot contract; always use `/host-dev/disk/by-path/...` symlinks if overriding `BAY_DEVICE_MAP` in the custom-app YAML. This app only changes the red alert GPIOs; it leaves the green/activity LEDs alone.

## Behavior

The status LED is disabled when the service starts. The app first removes the AS6510T status GPIO (IT8625E GP47) from the hardware blink engine, then drives it to the vendor-compatible off level. Disk inventory and health come from TrueNAS `disk.query` and `alert.list`; the app sets a bay's red LED when an active TrueNAS alert references that disk. Healthy disks have their red alert LED turned off, and transient API connection errors preserve the previous disk LED states rather than falsely marking every bay faulty; the existing green/activity state is left alone.
The LCD line 1 is `TrueNAS AS6510T`. Line 2 is one of:

```text
SMART OK n/n
SMART ERR D1,D2
SMART NO DISKS
```

The LCD waits six seconds for the controller's automatic `Please wait...` startup animation to finish, explicitly clears the display, then displays `TrueNAS AS6510T` on line 1 and the NAS primary IP address on line 2. Outgoing LCD frames use the protocol length field required by the ASUSTOR controller. The API result replaces line 2 with the current disk status. It is powered on at startup and after any valid LCD button event, then powered off after 30 seconds without a button event. The delay is configurable with `LCD_STARTUP_DELAY_SECONDS`. The serial protocol is the one implemented by https://github.com/mafredri/lcm.

## Rollback

Stop and delete the custom app. It only owns `/dev/ttyS1` and the documented IT87 GPIOs while running. If the app is stopped, the LCD is left powered off and disk LEDs remain at their last hardware state; restore them with the vendor-compatible driver or reboot the NAS.

## Tests

Run the pure logic tests on a development machine:

```sh
python3 -m unittest discover -s tests -v
```

Hardware tests must be performed on the AS6510T itself and should start with the LCD only. Do not write arbitrary values to `/dev/port` or Intel PCH GPIOs.
