// File mẫu JavaScript có hàm thường, arrow function và class method

const MAX_RETRIES = 3;

function renderGreetingVulnerable(container, username) {
    // Lỗ hổng DOM XSS (CWE-79)
    container.innerHTML = "<div class='welcome'>Hello " + username + "</div>";
}

const renderGreetingSafe = (container, username) => {
    const div = document.createElement("div");
    div.className = "welcome";
    div.textContent = `Hello ${username}`;
    container.replaceChildren(div);
};

class TokenStore {
    saveToken(key, value) {
        return Map.prototype.set.call(this.store, key, value);
    }
}

module.exports = { MAX_RETRIES, renderGreetingVulnerable, renderGreetingSafe, TokenStore };
