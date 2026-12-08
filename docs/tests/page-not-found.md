# 404 (Page not Found)
[![Regression Test - 404 (Page not Found) Test](https://github.com/Webperf-se/webperf_core/actions/workflows/regression-test-404.yml/badge.svg)](https://github.com/Webperf-se/webperf_core/actions/workflows/regression-test-404.yml)

This test checks if you have set up a 404 (page not found) page correctly.
It is run by [plugin-pagenotfound](https://github.com/Webperf-se/plugin-pagenotfound), which requests an address on your domain that should not exist and verifies the following:
- HTTP status code is 404
- The resource returned is HTML
- The HTML has a `title` element
- The HTML has a `h1` element
- The body text is at least 150 characters
- The `title`, `h1` or body text contains a phrase that a page not found page is expected to show, in the language of the page

## Where the message must be

The test reads the HTML your server sends with the 404 status, before any JavaScript runs.

- **Send the message from the server.** The server already knows that the page does not exist when it sets the status code, so it can send the message in the same response. A message that only JavaScript renders gives an empty page to visitors whose scripts fail to load, and to search engines, link checkers and other tools. Error pages are shown when something has gone wrong, which is when scripts are most likely to fail. A response with scripts but no text gets `no-valid-text-found` with a note that the message is probably rendered by JavaScript.
- **Put the message in the main content.** If the page has a `main` element, only `main` is read, also when it is empty. Without `main`, `body` is read.
- **Use a heading for it.** A `h1` that says what happened, for example "Page not found", and a `title` that says the same.

From the main content the test leaves out what is not the message:

- `nav`, links, form fields and buttons.
- The site header and site footer, which are `header` and `footer` elements outside `article`, `aside`, `main`, `nav` and `section`. A `header` inside the content, such as `<article><header><h1>`, is kept. This is the same rule that makes them the banner and contentinfo landmarks for screen readers.
- Forms such as search and feedback. A form that holds the page's `h1`, as when the whole page is one form, is kept without its fields and buttons.
- `script`, `style`, `noscript` and `template`.

## Languages

The phrases are chosen from the `lang` attribute of the `html` element, for example `sv-SE` uses the Swedish phrases.
There are phrase lists for Danish, English, Finnish, French, German, Icelandic, Italian, Norwegian (`nb` and `nn` use the same list), Spanish and Swedish.
You find them in the [locale folder of plugin-pagenotfound](https://github.com/Webperf-se/plugin-pagenotfound/tree/main/locale).

- **The message has to be in the page's language.** A page marked as Swedish that says "Oops! That page can't be found." fails the rule: a visitor who reads Swedish gets the message in another language, and a screen reader reads it with Swedish pronunciation. The issue says which language the message was found in, for example "Not found text found in English, but the page's language is Swedish". Fix it by translating the message, or by correcting `lang` if the page really is in English.
- A page without a `lang` attribute is checked against the phrases of every language.
- A page in a language without a phrase list is also checked against the phrases of every language, and gets the warning `no-unsupported-locale-use`.

Matching ignores case. A phrase must start a word but may be followed by more letters, so `trasig länk` matches "trasiga länkar", but `rebuilt` does not match "prebuilt". The lists leave out single common words, such as "sorry" or "saknas", since they also show up on ordinary pages.

## How are rating being calculated?

Every rule that fails is an issue with a severity:

| Rule | Checks | Severity |
| --- | --- | --- |
| `no-valid-response-status-code` | HTTP status code is 404 | error |
| `no-valid-text-found` | The page has body text | error |
| `invalid-text-found` | The body text is at least 150 characters | warning |
| `no-valid-title-found` | The HTML has a `title` element with text | warning |
| `no-valid-h1-found` | The HTML has a `h1` element with text | warning |
| `no-valid-not-found-text-in-body` | A page not found phrase in the page's language is found | warning |
| `no-unsupported-locale-use` | There is a phrase list for the language of the page | warning |
| `no-network` | The response is HTML | warning |
| `has-unexpected-404-response` | Other requested pages do not return 404 | warning |

All rules except `no-network` belong to the standards category.
The category starts at 100 points, every error deducts 10 points and every warning deducts 1 point.
The points are then converted to a rating from 1 to 5.

## Read more

Links to other sources where you can test or read more

## How to setup?

### Prerequirements

* Fork this repository
* Your site needs to be reachable from the machine running this test.

### Setup with GitHub Actions

Read more on the [general page for github actions](../getting-started-github-actions.md).

### Setup Locally

* Follow [general local setup steps for this repository](../getting-started-local.md)

## FAQ

No frequently asked questions yet :)
