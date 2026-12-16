let currentQuote = null;
let favorites = loadFavorites();

const quoteText = document.getElementById("quote-text");
const quoteAuthor = document.getElementById("quote-author");
const newQuoteButton = document.getElementById("new-quote-btn");
const favoriteButton = document.getElementById("favorite-btn");
const favoritesList = document.getElementById("favorites-list");

function displayQuote(quote) {
    if (!quote) return;

    currentQuote = quote;
    quoteText.textContent = `"${quote.text}"`;
    quoteAuthor.textContent = `— ${quote.author}`;

    updateFavoriteButton();
}

function updateFavoriteButton() {
    const saved = isFavorite(favorites, currentQuote.id);

    favoriteButton.textContent = saved
        ? "Remove from Favorites"
        : "Add to Favorites";

    favoriteButton.setAttribute("aria-pressed", saved);
}

function renderFavorites() {
    favoritesList.innerHTML = "";

    favorites.forEach(id => {
        const quote = QUOTES.find(item => item.id === id);

        if (!quote) return;

        const li = document.createElement("li");
        const text = document.createElement("p");
        const author = document.createElement("p");
        const removeButton = document.createElement("button");

        text.textContent = `"${quote.text}"`;
        author.textContent = `— ${quote.author}`;
        removeButton.textContent = "Remove";
        removeButton.type = "button";

        removeButton.addEventListener("click", () => {
            favorites = toggleFavorite(favorites, quote.id);
            saveFavorites(favorites);
            renderFavorites();

            if (currentQuote.id === quote.id) {
                updateFavoriteButton();
            }
        });

        li.append(text, author, removeButton);
        favoritesList.appendChild(li);
    });
}

function showNewQuote() {
    const quote = pickRandomQuote(
        QUOTES,
        Math.random,
        currentQuote ? currentQuote.id : null
    );

    displayQuote(quote);
}

function toggleCurrentFavorite() {
    if (!currentQuote) return;

    favorites = toggleFavorite(favorites, currentQuote.id);
    saveFavorites(favorites);
    updateFavoriteButton();
    renderFavorites();
}

newQuoteButton.addEventListener("click", showNewQuote);
favoriteButton.addEventListener("click", toggleCurrentFavorite);

renderFavorites();
showNewQuote();