
const profileForm = document.getElementById("profileForm");
const studentName = document.getElementById("studentName");
const studentEmail = document.getElementById("studentEmail");
const message = document.getElementById("message");

// Load saved profile data
window.addEventListener("load", function() {
    const savedName = localStorage.getItem("studentName");
    const savedEmail = localStorage.getItem("studentEmail");

    if (savedName) {
        studentName.value = savedName;
    }

    if (savedEmail) {
        studentEmail.value = savedEmail;
    }
});

// Save profile data
profileForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const name = studentName.value.trim();
    const email = studentEmail.value.trim();

    if (name === "" || email === "") {
        message.textContent = "Please fill in all fields.";
        return;
    }

    localStorage.setItem("studentName", name);
    localStorage.setItem("studentEmail", email);

    message.textContent = "Profile saved successfully!";
});

