interface QuizChoice {
  id: number;
  text: string;
  correct: boolean;
}

interface QuizQuestion {
  id: number;
  kind: "learn" | "match";
  text: string;
  explanation: string;
  choices: QuizChoice[];
}

const form = document.getElementById("quiz") as HTMLFormElement;
const body = document.getElementById("quiz-body") as HTMLDivElement;
const locationStep = document.getElementById("location-step") as HTMLTemplateElement;

let questions: QuizQuestion[] = [];
let current = 0;
const answers: Record<number, number> = {};
let coords: { latitude: number; longitude: number } | null = null;

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className: string,
  text = ""
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function showProgress(): void {
  const total = questions.length + 1;
  const progress = el("div", "quiz-progress");
  const bar = el("div", "quiz-progress-bar");
  bar.style.width = `${(current / total) * 100}%`;
  progress.appendChild(bar);
  body.appendChild(progress);
}

function showIntro(): void {
  body.innerHTML = "";
  const learnCount = questions.filter((q) => q.kind === "learn").length;
  body.appendChild(el("h3", "thq-heading-3", "Ready to find your dog?"));
  body.appendChild(
    el(
      "p",
      "thq-body-large",
      `First there are ${learnCount} quick questions about what adopting a dog involves, ` +
        `then ${questions.length - learnCount} about you so we can match you with dogs that fit.`
    )
  );
  const start = el("button", "thq-button-filled", "Start");
  start.type = "button";
  start.addEventListener("click", showQuestion);
  body.appendChild(start);
}

function showQuestion(): void {
  if (current >= questions.length) {
    showLocation();
    return;
  }

  const question = questions[current];
  body.innerHTML = "";
  showProgress();
  body.appendChild(
    el("span", "thq-body-small quiz-step", `Question ${current + 1} of ${questions.length}`)
  );
  body.appendChild(el("h3", "thq-heading-3", question.text));

  const list = el("div", "quiz-choices");
  for (const choice of question.choices) {
    const button = el("button", "quiz-choice thq-body-small", choice.text);
    button.type = "button";
    button.addEventListener("click", () => pick(question, choice, list, button));
    list.appendChild(button);
  }
  body.appendChild(list);
}

function pick(
  question: QuizQuestion,
  choice: QuizChoice,
  list: HTMLDivElement,
  button: HTMLButtonElement
): void {
  answers[question.id] = choice.id;

  if (question.kind === "match") {
    current++;
    showQuestion();
    return;
  }

  const buttons = list.querySelectorAll("button");
  buttons.forEach((b, i) => {
    b.disabled = true;
    if (question.choices[i].correct) {
      b.classList.add("right");
    }
  });
  if (!choice.correct) {
    button.classList.add("wrong");
  }

  const note = el("p", "thq-body-small quiz-note");
  note.textContent = (choice.correct ? "Correct! " : "Not quite. ") + question.explanation;
  body.appendChild(note);

  const next = el("button", "thq-button-filled", "Next");
  next.type = "button";
  next.addEventListener("click", () => {
    current++;
    showQuestion();
  });
  body.appendChild(next);
}

function showLocation(): void {
  body.innerHTML = "";
  showProgress();
  body.appendChild(locationStep.content.cloneNode(true));

  const locate = document.getElementById("locate") as HTMLButtonElement;
  const status = document.getElementById("locate-status") as HTMLParagraphElement;
  const city = document.getElementById("city") as HTMLSelectElement;

  locate.addEventListener("click", () => {
    if (!navigator.geolocation) {
      status.textContent = "Your browser can't share your location, pick a city instead.";
      return;
    }
    status.textContent = "Finding you...";
    navigator.geolocation.getCurrentPosition(
      (position) => {
        coords = position.coords;
        city.disabled = true;
        status.textContent = "Got it, using your current location.";
      },
      () => {
        status.textContent = "Couldn't get your location, pick a city instead.";
      }
    );
  });
}

async function submit(event: Event): Promise<void> {
  event.preventDefault();
  if (current < questions.length) {
    return;
  }

  const city = document.getElementById("city") as HTMLSelectElement;
  const radius = document.getElementById("radius") as HTMLSelectElement;
  const token = form.querySelector<HTMLInputElement>("[name=csrfmiddlewaretoken]");

  const response = await fetch(form.dataset.submit as string, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token ? token.value : "",
    },
    body: JSON.stringify({
      answers,
      city: city.value,
      latitude: coords ? coords.latitude : null,
      longitude: coords ? coords.longitude : null,
      max_distance_km: radius.value || null,
    }),
  });

  if (!response.ok) {
    showError("Something went wrong saving your answers, please try again.");
    return;
  }
  const data = await response.json();
  window.location.href = data.url;
}

function showError(message: string): void {
  const old = body.querySelector(".quiz-error");
  if (old) {
    old.remove();
  }
  body.appendChild(el("p", "thq-body-small quiz-error", message));
}

async function loadQuiz(): Promise<void> {
  try {
    const response = await fetch(form.dataset.questions as string);
    const data = await response.json();
    questions = data.questions;
  } catch {
    questions = [];
  }

  if (questions.length === 0) {
    body.innerHTML = "";
    showError("The quiz could not be loaded right now.");
    return;
  }
  showIntro();
}

form.addEventListener("submit", submit);
loadQuiz();
