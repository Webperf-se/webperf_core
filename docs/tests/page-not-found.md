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

The body text is taken from `main`, or from `body` if the page has no `main`.
Links, `nav`, `header`, `footer`, forms and buttons are left out.

## Languages

The phrases are chosen from the `lang` attribute of the `html` element, for example `sv-SE` uses the Swedish phrases.
There are phrase lists for Danish, English, Finnish, French, German, Icelandic, Italian, Norwegian (`nb` and `nn` use the same list), Spanish and Swedish.
You find them in the [locale folder of plugin-pagenotfound](https://github.com/Webperf-se/plugin-pagenotfound/tree/main/locale).

- A page without a `lang` attribute is checked against the phrases of every language.
- A page in a language without a phrase list is also checked against the phrases of every language, and gets the warning `no-unsupported-locale-use`.

Matching ignores case and finds a phrase anywhere in the text, also inside a longer word.

## How are rating being calculated?

Every rule that fails is an issue with a severity:

| Rule | Checks | Severity |
| --- | --- | --- |
| `no-valid-response-status-code` | HTTP status code is 404 | error |
| `no-valid-text-found` | The page has body text | error |
| `invalid-text-found` | The body text is at least 150 characters | warning |
| `no-valid-title-found` | The HTML has a `title` element with text | warning |
| `no-valid-h1-found` | The HTML has a `h1` element with text | warning |
| `no-valid-not-found-text-in-body` | A page not found phrase is found | warning |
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
