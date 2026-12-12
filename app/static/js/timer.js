(function () {
  "use strict";

  const timer = document.getElementById("timer");
  const form = document.getElementById("quiz-form");
  let remaining = Number(timer.dataset.seconds);

  function tick() {
    const minutes = Math.floor(remaining / 60);
    const seconds = remaining % 60;
    timer.textContent = "Time: " + minutes + ":" + String(seconds).padStart(2, "0");
    if (remaining <= 0) {
      form.submit();
      return;
    }
    remaining -= 1;
  }

  tick();
  setInterval(tick, 1000);
})();
