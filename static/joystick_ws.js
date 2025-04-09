const socket = io();

function setupJoystick(containerId, stickName) {
    const container = document.getElementById(containerId);
    const stick = container.querySelector('.stick');
    const centerX = container.clientWidth / 2;
    const centerY = container.clientHeight / 2;
    const maxDist = container.clientWidth / 2 - stick.clientWidth / 2;

    let dragging = false;
    let normX = 0;
    let normY = 0;
    let intervalId = null;

    const startDrag = (e) => {
        dragging = true;
        moveStick(e);
        intervalId = setInterval(() => {
            if (dragging) {
                emitJoystickData();
            }
        }, 33); // ~30 updates per second
    };

    const stopDrag = () => {
        dragging = false;
        clearInterval(intervalId);
        intervalId = null;
        normX = 0;
        normY = 0;
        stick.style.left = `${centerX - stick.clientWidth / 2}px`;
        stick.style.top = `${centerY - stick.clientHeight / 2}px`;
        emitJoystickData();
    };

    const moveStick = (e) => {
        if (!dragging) return;

        const rect = container.getBoundingClientRect();
        const x = (e.touches ? e.touches[0].clientX : e.clientX) - rect.left - centerX;
        const y = (e.touches ? e.touches[0].clientY : e.clientY) - rect.top - centerY;

        const dist = Math.min(Math.sqrt(x * x + y * y), maxDist);
        const angle = Math.atan2(y, x);

        const offsetX = dist * Math.cos(angle);
        const offsetY = dist * Math.sin(angle);

        const logicalX = offsetX / maxDist;
        const logicalY = -offsetY / maxDist;
        normX = +logicalX.toFixed(2);
        normY = +logicalY.toFixed(2);

        stick.style.left = `${centerX + offsetX - stick.clientWidth / 2}px`;
        stick.style.top = `${centerY + offsetY - stick.clientHeight / 2}px`;
    };

    const emitJoystickData = () => {
        socket.emit('joystick_move', {
            stick: stickName,
            x: normX,
            y: normY
        });
    };

    container.addEventListener('mousedown', startDrag);
    container.addEventListener('mousemove', moveStick);
    document.addEventListener('mouseup', stopDrag);

    container.addEventListener('touchstart', startDrag);
    container.addEventListener('touchmove', moveStick);
    document.addEventListener('touchend', stopDrag);
}

setupJoystick('left-stick', 'left');
setupJoystick('right-stick', 'right');

