(() => {
    const themeKey = "campusfix-theme";
    const root = document.documentElement;
    const savedTheme = localStorage.getItem(themeKey);

    const applyTheme = (theme) => {
        root.dataset.theme = theme === "dark" ? "dark" : "light";
    };

    const updateButton = (button) => {
        const dark = root.dataset.theme === "dark";
        const icon = button.querySelector(".theme-toggle-icon");
        const text = button.querySelector(".theme-toggle-text");

        if (icon) icon.textContent = dark ? "☀️" : "🌙";
        if (text) text.textContent = dark ? "Light" : "Dark";
        button.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
        button.setAttribute("title", "Toggle light/dark mode");
    };

    applyTheme(savedTheme);

    document.addEventListener("DOMContentLoaded", () => {
        const button = document.getElementById("adminThemeToggle");
        if (!button) return;

        updateButton(button);
        button.addEventListener("click", () => {
            const nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
            localStorage.setItem(themeKey, nextTheme);
            applyTheme(nextTheme);
            updateButton(button);
        });
    });
})();
