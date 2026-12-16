# Umbra Configs

Ready-made [Umbra](https://github.com/RHineIx/Umbra) custom-hook configurations,
one config per file. The catalog index (`catalog.json`) is generated
automatically from the files in `configs/` — never edit it by hand.

## Use it in Umbra

In Umbra, open **Custom hooks → Sources** and add this catalog URL:

```
https://raw.githubusercontent.com/RHineIx/Umbra-Configs/main/catalog.json
```

Importing a configuration opens a draft for review; nothing is enabled
automatically.

## Submit a configuration

No forking and no pull request needed:

1. Export your config from Umbra (**Library → ⋮ → Export JSON**).
2. Open the [submission page](https://rhineix.github.io/Umbra/submit/),
   choose the exported file, and press **Continue on GitHub** — or fill in
   the [issue form](https://github.com/RHineIx/Umbra-Configs/issues/new?template=add-config.yml)
   directly.
3. Press **Submit** on GitHub. That is all.

A maintainer reviews the request and approves it with the `approved`
label; the configuration is then published to the catalog automatically
and the request is closed with a link to the published file. If something
is wrong with the submission, the reason is commented on the request so
you can fix it.

Prefer a pull request? That still works: add one file per configuration
at `configs/<package>/<slug>.json` (plus an optional
`<slug>.meta.json`), and CI validates it and regenerates the index after
merge. See [CONTRIBUTING.md](CONTRIBUTING.md) for the rules.
