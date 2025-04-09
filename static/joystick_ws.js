const socket = io();

function setupJoystick(containerId, stickName) {
    const container = document.getElementById(containerId);
    const stick = container.querySelector('.stick');
    const centerX = container.clientWidth / 2;
    const centerY = container.clientHeight / 2;
    const maxDist = container.clientWidth / 2 - stick.clientWidth / 2;

    let pointerId = null;
    let normX = 0;
    let normY = 0;
    let intervalId = null;

    const getEventPosition = (e) => {
        const rect = container.getBoundingClientRect();
        return {
            x: e.clientX - rect.left - centerX,
            y: e.clientY - rect.top - centerY,
        };
    };

    const moveStick = (e) => {
        if (e.pointerId !== pointerId) return;

        const { x, y } = getEventPosition(e);
        const dist = Math.min(Math.sqrt(x * x + y * y), maxDist);
        const angle = Math.atan2(y, x);

        const offsetX = dist * Math.cos(angle);
        const offsetY = dist * Math.sin(angle);

        normX = +(offsetX / maxDist).toFixed(2);
        normY = +(-offsetY / maxDist).toFixed(2); // invert Y for up = positive

        stick.style.left = `${centerX + offsetX - stick.clientWidth / 2}px`;
        stick.style.top = `${centerY + offsetY - stick.clientHeight / 2}px`;
    };

    const sendData = () => {
        socket.emit('joystick_move', {
            stick: stickName,
            x: normX,
            y: normY,
        });
    };

    const startDrag = (e) => {
        if (pointerId !== null) return; // already active

        pointerId = e.pointerId;
        stick.setPointerCapture(pointerId);
        moveStick(e);

        intervalId = setInterval(sendData, 33);
    };

    const endDrag = (e) => {
        if (e.pointerId !== pointerId) return;

        clearInterval(intervalId);
        intervalId = null;
        pointerId = null;

        normX = 0;
        normY = 0;
        stick.style.left = `${centerX - stick.clientWidth / 2}px`;
        stick.style.top = `${centerY - stick.clientHeight / 2}px`;

        sendData();
    };

    stick.addEventListener('pointerdown', startDrag);
    stick.addEventListener('pointermove', moveStick);
    stick.addEventListener('pointerup', endDrag);
    stick.addEventListener('pointercancel', endDrag);
}

setupJoystick('left-stick', 'left');
setupJoystick('right-stick', 'right');

