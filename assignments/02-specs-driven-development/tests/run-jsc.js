const fs = require("fs");
const vm = require("vm");

const files = [
    "js/quotes.js",
    "js/quote-logic.js"
];

const context = vm.createContext({
    console,
    Math,
    JSON,
    localStorage: {
        getItem: () => null,
        setItem: () => {},
        removeItem: () => {}
    }
});

for (const file of files) {
    const code = fs.readFileSync(file, "utf8");
    vm.runInContext(code, context, { filename: file });
}

const testCode = fs.readFileSync("tests/quote-logic.test.js", "utf8");
vm.runInContext(testCode, context, { filename: "quote-logic.test.js" });