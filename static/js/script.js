document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flashcard[data-card-id]").forEach((card) => {
    const startedAt = Date.now();
    const submitButton = card.querySelector(".submit-answer-btn");
    const studyButtons = card.querySelectorAll(".study-btn");
    const resultBox = card.querySelector(".answer-result");
    const explanation = card.querySelector(".explanation");

    submitButton?.addEventListener("click", async () => {
      const selected = card.querySelector('input[type="radio"]:checked');
      if (!selected) {
        resultBox.textContent = "Please select an option first.";
        resultBox.className = "answer-result incorrect";
        resultBox.hidden = false;
        return;
      }

      submitButton.disabled = true;
      submitButton.textContent = "Checking...";
      const payload = {
        flashcard_id: Number(card.dataset.cardId),
        selected_answer: selected.value,
        confidence: Number(card.querySelector('input[name^="confidence-"]:checked')?.value || 2),
        response_time: Math.max(0, (Date.now() - startedAt) / 1000)
      };

      try {
        const response = await fetch("/check-answer", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok || !data.success) throw new Error(data.message || "Could not check answer.");

        resultBox.textContent = data.is_correct
          ? "✓ Correct! Great job."
          : `✗ Not quite. Correct answer: ${data.correct_answer}`;
        resultBox.className = `answer-result ${data.is_correct ? "correct" : "incorrect"}`;
        resultBox.hidden = false;
        if (explanation) {
          explanation.hidden = false;
          explanation.querySelector("p").textContent = data.explanation || "No explanation available.";
        }

        card.querySelectorAll('input[type="radio"]').forEach(input => input.disabled = true);
        submitButton.textContent = "Answer checked";
        card.dataset.answerChecked = "true";
        card.querySelector(".card-actions").style.display = "block";
        card.dataset.responseTime = String(payload.response_time);
      } catch (error) {
        submitButton.disabled = false;
        submitButton.textContent = "Check answer";
        window.alert(error.message);
      }
    });

    studyButtons.forEach((button) => {
      button.addEventListener("click", async () => {
        if (card.dataset.answerChecked !== "true" || button.disabled) return;
        const confidence = Number(card.querySelector('input[name^="confidence-"]:checked')?.value || 2);
        const selected = card.querySelector('input[type="radio"]:checked');
        const payload = {
          flashcard_id: Number(card.dataset.cardId),
          selected_answer: selected?.value || "",
          study_rating: button.dataset.result,
          confidence,
          response_time: Number(card.dataset.responseTime || 0)
        };
        studyButtons.forEach(item => item.disabled = true);
        button.textContent = "Saving...";
        try {
          const response = await fetch("/study", {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload)
          });
          const data = await response.json();
          if (!response.ok || !data.success) throw new Error(data.message || "Unable to save review.");
          const message = document.createElement("p");
          message.className = "study-recorded";
          message.textContent = `✓ Saved. Next review: ${data.next_review}`;
          card.querySelector(".card-actions").appendChild(message);
        } catch (error) {
          studyButtons.forEach(item => item.disabled = false);
          button.textContent = button.dataset.result;
          window.alert(error.message);
        }
      });
    });
  });
});
