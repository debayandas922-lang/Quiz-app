const $ = (id) => document.getElementById(id);
const screens = ["start-screen", "loading-screen", "quiz-screen", "result-screen"];

let quiz = null;        // quiz data from the server
let current = 0;
let score = 0;
let correctCount = 0;
let timeLeft = 0;
let timerId = null;
let answered = false;
let difficulty = "easy";

function show(id) {
  screens.forEach((s) => $(s).classList.toggle("hidden", s !== id));
}

// Difficulty buttons
document.querySelectorAll(".diff").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".diff").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    difficulty = btn.dataset.value;
  });
});

$("start-btn").addEventListener("click", startQuiz);
$("next-btn").addEventListener("click", nextQuestion);
$("restart-btn").addEventListener("click", () => show("start-screen"));

async function startQuiz() {
  $("error").textContent = "";
  show("loading-screen");
  try {
    const res = await fetch("/api/quiz", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic: $("topic").value,
        difficulty,
        count: $("count").value,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Something went wrong");
    quiz = data;
    current = 0; score = 0; correctCount = 0;
    $("score").textContent = "Score: 0";
    show("quiz-screen");
    loadQuestion();
  } catch (err) {
    show("start-screen");
    $("error").textContent = err.message;
  }
}

function loadQuestion() {
  answered = false;
  const q = quiz.questions[current];
  $("progress").textContent = `${current + 1} / ${quiz.questions.length}`;
  $("question").textContent = q.question;
  $("explanation").textContent = "";
  $("next-btn").classList.add("hidden");

  const box = $("options");
  box.innerHTML = "";
  q.options.forEach((text, i) => {
    const b = document.createElement("button");
    b.className = "option";
    b.textContent = text;
    b.addEventListener("click", () => submitAnswer(i));
    box.appendChild(b);
  });
  startTimer();
}

function startTimer() {
  clearInterval(timerId);
  timeLeft = quiz.time_per_question;
  updateTimer();
  timerId = setInterval(() => {
    timeLeft -= 1;
    updateTimer();
    if (timeLeft <= 0) submitAnswer(-1); // time's up
  }, 1000);
}

function updateTimer() {
  $("timer").textContent = timeLeft;
  $("timer").classList.toggle("low", timeLeft <= 5);
  $("bar-fill").style.width = `${(timeLeft / quiz.time_per_question) * 100}%`;
}

async function submitAnswer(choice) {
  if (answered) return;
  answered = true;
  clearInterval(timerId);
  document.querySelectorAll(".option").forEach((o) => (o.disabled = true));

  try {
    const res = await fetch("/api/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        quiz_id: quiz.quiz_id, index: current, choice, time_left: Math.max(timeLeft, 0),
      }),
    });
    const r = await res.json();
    const opts = document.querySelectorAll(".option");
    opts[r.correct_index].classList.add("correct");
    if (!r.correct && choice >= 0) opts[choice].classList.add("wrong");

    score = r.score;
    if (r.correct) correctCount++;
    $("score").textContent = `Score: ${score}`;
    const note = choice === -1 ? "Time's up! " : r.correct ? `+${r.points} points. ` : "";
    $("explanation").textContent = note + r.explanation;
  } catch (err) {
    $("explanation").textContent = "Could not check answer.";
  }

  const last = current === quiz.questions.length - 1;
  $("next-btn").textContent = last ? "See Results" : "Next";
  $("next-btn").classList.remove("hidden");
}

function nextQuestion() {
  if (current === quiz.questions.length - 1) return showResult();
  current++;
  loadQuestion();
}

function showResult() {
  $("final-score").textContent = score;
  $("summary").textContent =
    `${correctCount} of ${quiz.questions.length} correct · ${quiz.difficulty} · ${quiz.topic}`;
  show("result-screen");
}
