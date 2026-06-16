function check(event) {
    const usernameInput = document.getElementById('username');
    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');

    const usernameError = document.getElementById('usernameError');
    const emailError = document.getElementById('emailError');
    const passwordError = document.getElementById('passwordError');

    let isValid = true;

    // Reset old text blocks
    usernameError.textContent = "";
    emailError.textContent = "";
    passwordError.textContent = "";

    // Validate Username
    if (usernameInput.value.trim() === '') {
        usernameError.textContent = "Username is required.";
        isValid = false;
    }

    // Validate Email
    const emailValue = emailInput.value.trim();
    const emailRegx = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (emailValue === '') {
        emailError.textContent = "Email is required.";
        isValid = false;
    } else if (!emailRegx.test(emailValue)) {
        emailError.textContent = "Please enter a valid email address.";
        isValid = false;
    }

    // Validate Password
    if (passwordInput.value.trim() === '') {
        passwordError.textContent = "Password is required.";
        isValid = false;
    } else if (passwordInput.value.length < 8) {
        passwordError.textContent = "Password must be at least 8 characters.";
        isValid = false;
    }

    // Reject POST request if any field fails validation checks
    if (!isValid) {
        event.preventDefault();
    }
}
