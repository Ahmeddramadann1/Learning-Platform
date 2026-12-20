(() => {
    const lessonId = new URLSearchParams(location.search).get("id");
    const content = document.querySelector(".video-container");
    if (!content || !lessonId) return;

    const button = document.createElement("button");
    button.type = "button";
    button.className = "back-link";
    button.style.cssText = "border:0; cursor:pointer; font:inherit";
    button.textContent = "Mark as Complete";
    const message = document.createElement("p");
    message.setAttribute("role", "status");
    content.after(button, message);

    function showCompleted() {
        button.textContent = "✓ Completed";
        button.disabled = true;
        button.style.cursor = "default";
        message.textContent = "Lesson completed.";
    }

    if (document.currentScript.dataset.completed === "1") {
        showCompleted();
    }

    button.addEventListener("click", async () => {
        button.disabled = true;
        message.textContent = "Saving...";
        try {
            const response = await fetch("/api/progress/complete", {
                method: "POST",
                body: new URLSearchParams({lesson_id: lessonId})
            });
            if (response.status === 401) {
                location.href = "/login.html";
                return;
            }
            if (!response.ok || !(await response.json()).success) {
                throw new Error("Save failed");
            }
            showCompleted();
        } catch {
            button.disabled = false;
            message.textContent = "Could not save progress. Please try again.";
        }
    });
})();
