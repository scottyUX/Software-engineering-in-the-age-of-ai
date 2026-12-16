function pickRandomQuote(quotes, random = Math.random, currentQuoteId = null) {
    if (!quotes || quotes.length === 0) {
        return null;
    }

    let availableQuotes = quotes;

    if (currentQuoteId !== null && quotes.length > 1) {
        availableQuotes = quotes.filter(
            quote => quote.id !== currentQuoteId
        );
    }

    const randomIndex = Math.floor(random() * availableQuotes.length);

    return availableQuotes[randomIndex];
}
function isFavorite(favorites, quoteId) {
    return favorites.includes(quoteId);
}

function toggleFavorite(favorites, quoteId) {
    if (isFavorite(favorites, quoteId)) {
        return favorites.filter(id => id !== quoteId);
    }

    return [...favorites, quoteId];
}

function saveFavorites(favorites, storage = localStorage) {
    try {
        storage.setItem("favorites", JSON.stringify(favorites));
        return true;
    } catch (error) {
        return false;
    }
}

function loadFavorites(storage = localStorage) {
    try {
        const saved = storage.getItem("favorites");

        if (!saved) {
            return [];
        }

        const parsed = JSON.parse(saved);

        if (!Array.isArray(parsed)) {
            return [];
        }

        return parsed.filter(id =>
            Number.isInteger(id) &&
            QUOTES.some(quote => quote.id === id)
        );
    } catch (error) {
        return [];
    }
}