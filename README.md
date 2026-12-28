# ai.robots.txt

<img src="/assets/images/noai-logo.png" width="100" alt="No AI entry logo" />

The goal of this project is to exclude robots ("bots") used to train AI Large Language Models (LLMs) and bots invoked by LLMs. Bots used to construct regular search indices are not excluded, even when search results may be processed later by LLMs.
See [information about the listed crawlers](./table-of-bot-metrics.md) and the [FAQ](https://github.com/ai-robots-txt/ai.robots.txt/blob/main/FAQ.md).

A number of these crawlers have been sourced from [Known Agents](https://knownagents.com) and we appreciate the ongoing effort they put in to track these crawlers.

We encourage you to implement the list of excluded bots on your own site.
If you'd like to add a bot to the list, please see "Contributing" below.

## Usage

This repository provides the following files in the top-level directory[^root]:

- [`robots.txt`](./robots.txt)
- [`.htaccess`](./.htaccess)
- [`nginx-block-ai-bots.conf`](./nginx-block-ai-bots.conf)
- [`Caddyfile`](./Caddyfile)
- [`haproxy-block-ai-bots.txt`](./haproxy-block-ai-bots.txt)
- [`lighttpd-block-ai-bots.conf`](./lighttpd-block-ai-bots.conf)

[^root]: Other files with similar names appear in the directory `code/test_files`. These files are for test purposes only and you must not use them on your own site.

`robots.txt` implements the Robots Exclusion Protocol ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html)).

`.htaccess` may be used to configure web servers such as [Apache httpd](https://httpd.apache.org/docs/current/mod/mod_rewrite.html) to return an HTTP 403 Forbidden response when one of the listed AI crawlers sends a request to the web server.
Note that, as stated in the [httpd documentation](https://httpd.apache.org/docs/current/howto/htaccess.html), more performant methods than an `.htaccess` file exist.

The generated [`.htaccess`](./.htaccess) contains three directives.
Place the file in the document root of the site you want to protect (it also applies to subdirectories below it).
It requires Apache httpd with the `mod_rewrite` module enabled and a server configuration that allows `.htaccess` files to be processed.
In simplified form, with the long list of crawler names shortened, the file looks like this:

```
RewriteEngine On
RewriteCond %{HTTP_USER_AGENT} (\b(GPTBot|ClaudeBot|CCBot|...)\b) [NC]
RewriteRule !^/?robots\.txt$ - [F]
```

`RewriteEngine On` turns the rewrite rules on for this directory.
`RewriteCond` then tests the request's `User-Agent` header against the long alternation of listed crawler names.
The `[NC]` flag makes that test case-insensitive, and the names are wrapped in `\b(...)\b` so a name only matches when it appears as a whole word in the `User-Agent`, not as part of a longer unrelated word.

If, and only if, that condition matches, the `RewriteRule` decides what happens next.
Its pattern is negated: `!^/?robots\.txt$` matches every requested path except exactly `robots.txt`, with or without a leading slash.
The substitution is `-`, which means "leave the path unchanged": no file is rewritten and nothing is redirected, in particular not to `robots.txt`.
Instead, the `[F]` flag forces Apache httpd to answer with an HTTP 403 Forbidden response and stop processing the request, so the requested content is not served.
The crawler receives the server's default 403 error page, unless your server configuration defines a custom error page for 403 responses with `ErrorDocument`.
`[F]` on its own is enough to stop the request; older examples sometimes also write `[F,L]`, where `L` ("last") stops any further rewrite rules from running.

The one path that is not blocked is `robots.txt` itself.
A listed crawler can still fetch `/robots.txt` and read the `Disallow` rules in it, while requests for any other page from a listed crawler get a 403.
Requests whose `User-Agent` does not match the list, such as ordinary browsers, are not affected at all.
Because matching is based only on the `User-Agent` string the client sends, a crawler that sends a different or no `User-Agent` will not be matched by this file.

`nginx-block-ai-bots.conf` implements a Nginx configuration snippet that can be included in any virtual host `server {}` block via the `include` directive.

`Caddyfile` includes a Header Regex matcher group you can copy or import into your Caddyfile, the rejection can then be handled as followed `abort @aibots`

`haproxy-block-ai-bots.txt` may be used to configure HAProxy to block AI bots. To implement it:

1. Add the file to the config directory of HAProxy
2. Add the following lines in the `frontend` section:

   ```
   acl ai_robot hdr_sub(user-agent) -i -f /etc/haproxy/haproxy-block-ai-bots.txt
   http-request deny if ai_robot
   ```

   (Note that the path of the `haproxy-block-ai-bots.txt` may be different in your environment.)

`lighttpd-block-ai-bots.conf` can be included with `include "fragments/lighttpd-block-ai-bots.conf"` in your lighttpd configuration either globally or in any conditional section.

[Bing uses the data it crawls for AI and training, you may opt out by adding a `meta` tag to the `head` of your site.](./docs/additional-steps/bing.md)

### Related

- [Robots.txt Traefik plugin](https://plugins.traefik.io/plugins/681b2f3fba3486128fc34fae/robots-txt-plugin):
middleware plugin for [Traefik](https://traefik.io/traefik/) to automatically add rules of [robots.txt](./robots.txt)
file on-the-fly.

- Alternatively you can [manually configure Traefik](./docs/traefik-manual-setup.md) to centrally serve a static `robots.txt`.

- [Bot Ledger](https://farrelldan.github.io/ai-bot-directory/): free, static directory of verified AI crawlers with a one-click `robots.txt` and `llms.txt` generator. No signup required.

- [KI-Zugangsindex](https://peppe1337.github.io/ki-zugangsindex/): open dataset on how widely this kind of blocking is actually deployed in the German (`.de`) web, measured on a fixed panel of 600 domains so the same sites can be re-checked over time.

- [AI Crawler Census](https://ai-visibility.lastminutedealshq.com/data): open dataset measuring which of these crawlers the Tranco top 5,000 sites allow or block, with per-domain results published for each run so the same sites can be compared over time. Raw JSON, CC BY 4.0.

- [AI Discovery Radar](https://github.com/flober81/ai-discovery-radar): monthly measurement of how many websites actually publish the files that tell AI systems what they may read or use (`robots.txt`, `llms.txt`, `ai.txt`, `tdmrep.json` and similar), and whether those files can be fetched at all. Open data, CC BY 4.0.

- [AI Visibility Checker](https://linksthatrank.com/ai-visibility-checker/): checks whether various AI crawlers can reach a site, testing `robots.txt`, the CDN and the server, and shows exactly what blocks each one and how to fix it.

- [AI Crawler Access Checker](https://anobee.com/tools/ai-crawler-checker): checks which AI crawlers can access your website through robots.txt, shows which bots are allowed or blocked, identifies the exact rules responsible, and explains how your settings affect AI search, answers, and model training. 

## Contributing

Please note that AI-generated contributions are not permitted.

A note about contributing: updates should be added/made to `robots.json`. A GitHub action will then generate the updated `robots.txt`, `table-of-bot-metrics.md`, `.htaccess` and `nginx-block-ai-bots.conf`.

You can run the tests by [installing](https://www.python.org/about/gettingstarted/) Python 3, installing the dependencies:

```console
pip install -r requirements.txt
```

and then issuing:

```console
code/tests.py
```

The `.editorconfig` file provides standard editor options for this project. See [EditorConfig](https://editorconfig.org/) for more information.

## Releasing

Admins may ship a new release `v1.n` (where `n` increments the minor version of the current release) as follows:

- Navigate to the [new release page](https://github.com/ai-robots-txt/ai.robots.txt/releases/new) on GitHub.
- Click `Select tag`, choose `Create new tag`, enter `v1.n` in the pop-up, and click `Create`.
- Enter a suitable release title (e.g. `v1.n: adds user-agent1, user-agent2`).
- Click `Generate release notes`.
- Click `Publish release`.

A GitHub action will then add the asset `robots.txt` to the release. That's it.

## Subscribe to updates

You can subscribe to list updates via RSS/Atom with the releases feed:
`https://github.com/ai-robots-txt/ai.robots.txt/releases.atom`.

You can subscribe with [Feedly](https://feedly.com/i/subscription/feed/https://github.com/ai-robots-txt/ai.robots.txt/releases.atom), [Inoreader](https://www.inoreader.com/?add_feed=https://github.com/ai-robots-txt/ai.robots.txt/releases.atom), [The Old Reader](https://theoldreader.com/feeds/subscribe?url=https://github.com/ai-robots-txt/ai.robots.txt/releases.atom), [Feedbin](https://feedbin.me/?subscribe=https://github.com/ai-robots-txt/ai.robots.txt/releases.atom), or any other reader app.

Alternatively, you can also subscribe to new releases with your GitHub account by clicking the ⬇️ on "Watch" button at the top of this page, clicking "Custom" and selecting "Releases".

## License content with RSL

It is also possible to license your content to AI companies in `robots.txt` using
the [Really Simple Licensing](https://rslstandard.org) standard, with an option of
collective bargaining. A [plugin](https://github.com/Jameswlepage/rsl-wp) currently
implements RSL as well as payment processing for WordPress sites.

## Report abusive crawlers

If you use [Cloudflare's hard block](https://blog.cloudflare.com/declaring-your-aindependence-block-ai-bots-scrapers-and-crawlers-with-a-single-click) alongside this list, you can report abusive crawlers that don't respect `robots.txt` [here](https://docs.google.com/forms/d/e/1FAIpQLScbUZ2vlNSdcsb8LyTeSF7uLzQI96s0BKGoJ6wQ6ocUFNOKEg/viewform).
But even if you don't use Cloudflare's hard block, their list of [verified bots](https://radar.cloudflare.com/traffic/verified-bots) may come in handy.

## Additional resources

- [Blocking Bots with Nginx](https://rknight.me/blog/blocking-bots-with-nginx/) by Robb Knight
- [Blockin' bots.](https://ethanmarcotte.com/wrote/blockin-bots/) by Ethan Marcotte
- [Blocking Bots With 11ty And Apache](https://flamedfury.com/posts/blocking-bots-with-11ty-and-apache/) by fLaMEd fury
- [Blockin' bots on Netlify](https://www.jeremiak.com/blog/block-bots-netlify-edge-functions/) by Jeremia Kimelman
- [Blocking AI web crawlers](https://underlap.org/blocking-ai-web-crawlers) by Glyn Normington
- [Block AI Bots from Crawling Websites Using Robots.txt](https://originality.ai/ai-bot-blocking) by Jonathan Gillham, Originality.AI
- [AI Access Checker: see which AI crawlers a site's robots.txt allows or blocks](https://www.greadme.com/ai-access-checker) by Saar Twito, Greadme
