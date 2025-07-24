# Virtual gamepad

Install the dependencies:
```bash
pip install -r requirements.txt
```

Run the server:
```bash
python3 gamepad_server.py
```

Open the browser and navigate to `http://localhost:9000` to access the gamepad interface. 

Check help for available commands:
```bash
python3 gamepad_server.py --help
```

Remap command ROS 2 topic (if needed):
```bash
python3 gamepad_server.py --ros-args --remap cmd_vel:=base_link/cmd_vel
```
