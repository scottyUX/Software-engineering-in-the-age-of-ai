# Week 5 — Data Explorer MCP Server

## 1. Implementation

I implemented the `get_country_details(name)` MCP tool. It searches for countries by common name, official name, or cca3 code.

The tool returns:
- Currencies and symbols
- Languages
- Border country codes
- Flag SVG URL

I also improved both tools with input validation and error handling. Invalid inputs, missing countries, HTTP failures, timeouts, and invalid dataset responses return readable error messages.

## 2. MCP Client Testing

I registered the server in MCP Inspector using STDIO transport.

### search_countries

- Input: `query="Germany"`
- Result: The tool call completed successfully.
- Additional test: `query="Turkey"` returned Türkiye, with Ankara as its capital.

### get_country_details

- Input: `name="Turkey"`
- Result: Türkiye was returned with TRY currency, Turkish language, border codes, and the flag URL.
- Additional test: `name="DEU"` returned Germany and its country details.

## 3. Error Handling Tests

The following cases were tested:

- Empty search query: validation error returned.
- Invalid limit (`0`): validation error returned.
- Unknown country (`Atlantis`): not-found error returned.
- Empty country name: validation error returned.

## 4. Reflection

Building this MCP server helped me understand how tools expose structured data to AI clients. I learned how to register and test an STDIO server using MCP Inspector. Input validation and clear error messages are important because they help prevent tool failures from interrupting an agent workflow. I also learned how a public dataset can be wrapped in a reusable MCP interface.