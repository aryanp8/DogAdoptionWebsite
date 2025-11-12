"use strict";
const form = document.getElementById("quiz");
const body = document.getElementById("quiz-body");
const locationStep = document.getElementById("location-step");
let questions = [];
let current = 0;
const answers = {};
let coords = null;
function el(tag, className, text = "") {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}
function showProgress() {
    const total = questions.length + 1;
    const progress = el("div", "quiz-progress");
    const bar = el("div", "quiz-progress-bar");
    bar.style.width = `${(current / total) * 100}%`;
    progress.appendChild(bar);
    body.appendChild(progress);
}
function showIntro() {
    body.innerHTML = "";
    const learnCount = questions.filter((q) => q.kind === "learn").length;
    body.appendChild(el("h3", "thq-heading-3", "Ready to find your dog?"));
    body.appendChild(el("p", "thq-body-large", `First there are ${learnCount} quick questions about what adopting a dog involves, ` +
        `then ${questions.length - learnCount} about you so we can match you with dogs that fit.`));
    const start = el("button", "thq-button-filled", "Start");
    start.type = "button";
    start.addEventListener("click", showQuestion);
    body.appendChild(start);
}
function showQuestion() {
    if (current >= questions.length) {
        showLocation();
        return;
    }
    const question = questions[current];
    body.innerHTML = "";
    showProgress();
    body.appendChild(el("span", "thq-body-small quiz-step", `Question ${current + 1} of ${questions.length}`));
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
function pick(question, choice, list, button) {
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
function showLocation() {
    body.innerHTML = "";
    showProgress();
    body.appendChild(locationStep.content.cloneNode(true));
    const locate = document.getElementById("locate");
    const status = document.getElementById("locate-status");
    const city = document.getElementById("city");
    locate.addEventListener("click", () => {
        if (!navigator.geolocation) {
            status.textContent = "Your browser can't share your location, pick a city instead.";
            return;
        }
        status.textContent = "Finding you...";
        navigator.geolocation.getCurrentPosition((position) => {
            coords = position.coords;
            city.disabled = true;
            status.textContent = "Got it, using your current location.";
        }, () => {
            status.textContent = "Couldn't get your location, pick a city instead.";
        });
    });
}
async function submit(event) {
    event.preventDefault();
    if (current < questions.length) {
        return;
    }
    const city = document.getElementById("city");
    const radius = document.getElementById("radius");
    const token = form.querySelector("[name=csrfmiddlewaretoken]");
    const response = await fetch(form.dataset.submit, {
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
function showError(message) {
    const old = body.querySelector(".quiz-error");
    if (old) {
        old.remove();
    }
    body.appendChild(el("p", "thq-body-small quiz-error", message));
}
async function loadQuiz() {
    try {
        const response = await fetch(form.dataset.questions);
        const data = await response.json();
        questions = data.questions;
    }
    catch {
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
