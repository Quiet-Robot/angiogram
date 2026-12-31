# What `--focus` still misses

At 2,000 tokens. "Named only" means that no edited file was shown in detail, but one was named by path.

## Tuning changes

Of 480, 23 are named only and 2 are not listed:

- Django, "Added comment documenting Field.template_name": `django/forms/fields.py`. The subject says little that sets this file apart from others.
- Zod, "add Tajik (`tg`) locale": `packages/zod/src/v4/locales/index.ts`, a file without definitions whose text does not name the new locale yet.

Many of the 23 edit a file without definitions, such as `setup.py` in Requests or `typing.py` in Flask. Such a file has nothing to show but its path.

## Fresh changes

These are from the one run. Nothing was tuned on them. Of 720, 65 are named only and 11 are not listed. Their places in the ranking were not looked up.

| Project | Task | What was edited |
|---|---|---|
| FastAPI | Drop support for Python 3.10 | examples and one model file; the subject names none |
| FastAPI | Fix synchronous dependency cleanup on cancellation | `fastapi/concurrency.py` |
| Laravel framework | Display array values in AssertableJson whereNot failure messages | `Testing/Fluent/Concerns/Matching.php` |
| Laravel framework | Reject emails with leading whitespace | `Validation/Concerns/ValidatesAttributes.php` |
| Laravel framework | Apply fixes from StyleCI | `Pipeline/Pipeline.php`; the subject says nothing about the change |
| OkHttp | Make CacheInterceptor publicly instantiable | a test only, and tests count half |
| OkHttp | Make HTTP/2 retry assertions independent of recording order | a test only |
| Rails | Keep fractional seconds of defaults in schema.rb | `active_model/type/helpers/time_value.rb` |
| Svelte | notify stores when binding to a member of a store value | a compiler visitor, `shared/component.js` |
| Vite | key virtual entries by their id instead of resolving them against the cwd | `plugins/manifest.ts` |
| Vite | lower standard decorators by default | `plugins/oxc.ts` |
