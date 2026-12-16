function test(name, callback) {
    try {
        callback();
        console.log("PASS:", name);
    } catch (error) {
        console.error("FAIL:", name, "-", error.message);
        throw error;
    }
}

function assertEqual(actual, expected, message) {
    if (actual !== expected) {
        throw new Error(message || `Expected ${expected}, but got ${actual}`);
    }
}

function assertTrue(value, message) {
    if (!value) {
        throw new Error(message || "Expected value to be true");
    }
}

function assertDeepEqual(actual, expected, message) {
    const actualJSON = JSON.stringify(actual);
    const expectedJSON = JSON.stringify(expected);

    if (actualJSON !== expectedJSON) {
        throw new Error(message || `Expected ${expectedJSON}, but got ${actualJSON}`);
    }
}

// US1: Random quote selection tests

test("Quote list contains at least five quotes", function () {
    assertTrue(QUOTES.length >= 5);
});

test("Random quote selection returns a valid quote", function () {
    const quote = pickRandomQuote(QUOTES, () => 0);
    assertEqual(quote.id, QUOTES[0].id);
});

test("Random quote selection avoids repeating the current quote when possible", function () {
    const quote = pickRandomQuote(QUOTES, () => 0, QUOTES[0].id);
    assertEqual(quote.id, QUOTES[1].id);
});

// US2: Favorite management tests

test("isFavorite returns true for an existing favorite", function () {
    const favorites = [1, 2, 3];
    assertTrue(isFavorite(favorites, 2));
});

test("isFavorite returns false for a non-existing favorite", function () {
    const favorites = [1, 2, 3];
    assertEqual(isFavorite(favorites, 5), false);
});

test("toggleFavorite adds a quote to favorites", function () {
    const favorites = [1, 2];
    const updated = toggleFavorite(favorites, 3);
    assertDeepEqual(updated, [1, 2, 3]);
});

test("toggleFavorite removes an existing favorite", function () {
    const favorites = [1, 2, 3];
    const updated = toggleFavorite(favorites, 2);
    assertDeepEqual(updated, [1, 3]);
});

// US3: Local storage tests

test("saveFavorites stores favorites in localStorage", function () {
    const storage = createMockStorage();

    saveFavorites([1, 2, 3], storage);

    assertEqual(storage.getItem("favorites"), "[1,2,3]");
});

test("loadFavorites returns saved favorites", function () {
    const storage = createMockStorage();
    storage.setItem("favorites", "[1,2,3]");

    const result = loadFavorites(storage);

    assertDeepEqual(result, [1, 2, 3]);
});

test("loadFavorites returns empty array when storage is empty", function () {
    const storage = createMockStorage();

    const result = loadFavorites(storage);

    assertDeepEqual(result, []);
});

test("loadFavorites handles invalid stored data", function () {
    const storage = createMockStorage();
    storage.setItem("favorites", "invalid-json");

    const result = loadFavorites(storage);

    assertDeepEqual(result, []);
});

function createMockStorage() {
    const data = {};

    return {
        getItem: function (key) {
            return Object.prototype.hasOwnProperty.call(data, key)
                ? data[key]
                : null;
        },
        setItem: function (key, value) {
            data[key] = String(value);
        },
        removeItem: function (key) {
            delete data[key];
        }
    };
}