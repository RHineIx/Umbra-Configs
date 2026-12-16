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

## Add a configuration

1. Export your config from Umbra (**Library → ⋮ → Export JSON**).
2. Add it as `configs/<package>/<slug>.json`, for example
   `configs/com.example.app/example-pro.json`.
3. Optionally add `configs/<package>/<slug>.meta.json`:

   ```json
   {
     "versionName": "1.0",
     "author": "your-name",
     "description": "What this config does.",
     "testedAppVersion": "3.2.1"
   }
   ```

4. Open a pull request. CI validates the config and regenerates the index
   after merge.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the rules.
