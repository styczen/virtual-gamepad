# Virtual gamepad

Install the dependencies:
```bash
pip install -r requirements.txt
```

## Setup for Virtual Gamepad Device

1. Load the uinput kernel module:
```bash
sudo modprobe uinput
```

2. Add your user to the input group (optional, for persistent access):
```bash
sudo usermod -a -G input $USER
```

3. Create udev rule for uinput permissions (optional):
```bash
echo 'KERNEL=="uinput", MODE="0664", GROUP="input"' | sudo tee /etc/udev/rules.d/99-uinput.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

4. Reboot or log out and back in to apply group changes.

## Run the server

Run with sudo (if you haven't set up permissions):
```bash
sudo python3 gamepad_server.py
```

Or run normally (if permissions are configured):
```bash
python3 gamepad_server.py
```

Open the browser and navigate to `http://localhost:9000` to access the gamepad interface. 

## Verify virtual gamepad

Check if the virtual gamepad is detected:
```bash
ls /dev/input/js*
cat /proc/bus/input/devices | grep -A 5 "Virtual Gamepad"
```

Test with jstest (install with `sudo apt install joystick`):
```bash
jstest /dev/input/js0
```

Check help for available commands:
```bash
python3 gamepad_server.py --help
