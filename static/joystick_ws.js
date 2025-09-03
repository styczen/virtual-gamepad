// /static/joystick_ws.js
const socket = io();

/** ---------------- Joysticks ---------------- **/
function setupJoystick(containerId, stickName) {
    const container = document.getElementById(containerId);
    const stick = container.querySelector('.stick');

    let pointerId = null;
    let normX = 0;
    let normY = 0;
    let intervalId = null;

    const getCenter = () => {
        return {
            centerX: container.clientWidth / 2,
            centerY: container.clientHeight / 2,
            maxDist: container.clientWidth / 2 - stick.clientWidth / 2,
            rect: container.getBoundingClientRect(),
        };
    };

    const getEventPosition = (e, center, rect) => ({
        x: e.clientX - rect.left - center,
        y: e.clientY - rect.top - center,
    });

    const moveStick = (e) => {
        if (e.pointerId !== pointerId) return;
        const { centerX, centerY, maxDist, rect } = getCenter();
        const { x, y } = getEventPosition(e, centerX, rect);
        const dist = Math.min(Math.hypot(x, y), maxDist);
        const angle = Math.atan2(y, x);
        const offsetX = dist * Math.cos(angle);
        const offsetY = dist * Math.sin(angle);
        normX = +(offsetX / maxDist).toFixed(2);
        normY = +(-offsetY / maxDist).toFixed(2); // up = positive
        stick.style.left = `${centerX + offsetX}px`;
        stick.style.top = `${centerY + offsetY}px`;
    };

    const sendData = () => {
        socket.emit('joystick_move', { stick: stickName, x: normX, y: normY });
    };

    const startDrag = (e) => {
        if (pointerId !== null) return;
        pointerId = e.pointerId;
        stick.setPointerCapture(pointerId);
        moveStick(e);
        intervalId = setInterval(sendData, 33); // ~30 Hz
    };

    const endDrag = (e) => {
        if (e.pointerId !== pointerId) return;
        clearInterval(intervalId); intervalId = null;
        pointerId = null;
        normX = 0; normY = 0;
        stick.style.left = ``;
        stick.style.top = ``;
        socket.emit('joystick_move', { stick: stickName, x: 0, y: 0 });
    };

    stick.addEventListener('pointerdown', startDrag);
    stick.addEventListener('pointermove', moveStick);
    stick.addEventListener('pointerup', endDrag);
    stick.addEventListener('pointercancel', endDrag);
}

setupJoystick('left-stick', 'left');
setupJoystick('right-stick', 'right');


/** ---------------- Buttons (LB/RB) ---------------- **/
function emitButton(name, pressed) {
    socket.emit('button_press', { button: name, pressed });
}

// Map UI labels to backend names
const BUTTON_ALIASES = {
    L1: 'LB',
    R1: 'RB',
    // Action buttons if you enable them:
    A: 'A', B: 'B', X: 'X', Y: 'Y',
};

function setupShoulderButtons() {
    document.querySelectorAll('[data-button="L1"], [data-button="R1"]').forEach(btn => {
        const name = BUTTON_ALIASES[btn.dataset.button] || btn.dataset.button;
        const down = () => emitButton(name, true);
        const up = () => emitButton(name, false);
        btn.addEventListener('mousedown', down);
        btn.addEventListener('touchstart', (e) => { e.preventDefault(); down(); }, { passive: false });
        ['mouseup', 'mouseleave'].forEach(ev => btn.addEventListener(ev, up));
        btn.addEventListener('touchend', up);
        btn.addEventListener('touchcancel', up);
    });
}

setupShoulderButtons();


/** ---------------- Triggers (L2/R2 sliders) ---------------- **/
function setupTriggerSlider(inputEl, which, valueEl) {
    const update = () => {
        const pct = Math.max(0, Math.min(100, Number(inputEl.value) || 0));
        const val01 = +(pct / 100).toFixed(2); // 0..1 with 2 decimals
        socket.emit('trigger_move', { trigger: which, value: val01 });
        if (valueEl) valueEl.textContent = `${pct}%`;
    };

    // Emit on every change (drag) and on keyboard steps
    inputEl.addEventListener('input', update);
    inputEl.addEventListener('change', update);

    // Initialize
    update();
}

(function initTriggers() {
    const lIn = document.getElementById('trigger-left');
    const rIn = document.getElementById('trigger-right');
    const lVal = document.getElementById('trigger-left-value');
    const rVal = document.getElementById('trigger-right-value');
    if (lIn) setupTriggerSlider(lIn, 'left', lVal);   // LT
    if (rIn) setupTriggerSlider(rIn, 'right', rVal);  // RT
})();


/** ---------------- (Optional) Action buttons ---------------- **/
// function setupActionButtons() {
//   document.querySelectorAll('.action-btn').forEach(btn => {
//     const raw = btn.dataset.button; // "A","B","X","Y"
//     const name = BUTTON_ALIASES[raw] || raw;
//     const down = () => emitButton(name, true);
//     const up = () => emitButton(name, false);
//     btn.addEventListener('mousedown', down);
//     btn.addEventListener('touchstart', (e) => { e.preventDefault(); down(); }, { passive: false });
//     ['mouseup', 'mouseleave'].forEach(ev => btn.addEventListener(ev, up));
//     btn.addEventListener('touchend', up);
//     btn.addEventListener('touchcancel', up);
//   });
// }
// setupActionButtons();

/** ---------------- (Optional) D-pad as axes ---------------- **/
// function setupDpad() {
//   const send = (x, y) => socket.emit('dpad_move', { x, y });
//   const up =  () => send(0,  1);
//   const down =() => send(0, -1);
//   const left =() => send(-1, 0);
//   const right=() => send(1,  0);
//   const withPress = (el, fn) => {
//     const press = () => fn();
//     const release = () => send(0, 0);
//     el.addEventListener('mousedown', press);
//     el.addEventListener('touchstart', (e) => { e.preventDefault(); press(); }, { passive: false });
//     ['mouseup','mouseleave'].forEach(ev => el.addEventListener(ev, release));
//     el.addEventListener('touchend', release);
//     el.addEventListener('touchcancel', release);
//   };
//   withPress(document.querySelector('.dpad-up'), up);
//   withPress(document.querySelector('.dpad-down'), down);
//   withPress(document.querySelector('.dpad-left'), left);
//   withPress(document.querySelector('.dpad-right'), right);
// }
// setupDpad();

