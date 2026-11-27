
let timerInterval = null;
let secondsLeft = 60;

function updateTimerDisplay() {
    const display = document.getElementById("rest-timer-display");
    if (!display) return;
    const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
    const secs = String(secondsLeft % 60).padStart(2, "0");
    display.textContent = `${mins}:${secs}`;
}

function startTimer(durationSeconds) {
    clearInterval(timerInterval);
    secondsLeft = durationSeconds;
    updateTimerDisplay();

    timerInterval = setInterval(() => {
        secondsLeft--;
        updateTimerDisplay();
        if (secondsLeft <= 0) {
            clearInterval(timerInterval);
            alert("Rest time is over! Start your next set!");
        }
    }, 1000);
}

function stopTimer() {
    clearInterval(timerInterval);
}

function toggleAllExercises(source) {
    const checkboxes = document.querySelectorAll('input[name="completed_exercises"]');
    checkboxes.forEach(cb => cb.checked = source.checked);
}
