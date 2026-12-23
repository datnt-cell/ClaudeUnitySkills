# TMP memory/build size and the Localization package (mobile)

From Unity docs, plus TMP source (ugui 2.6.0, newer than the 2.0 of 6.3: recheck there). None of it
was run here; [unverified] = from experience only. Fallback chains and glyph gates: procedures P8,
P18, P21.

## TMP font assets

### Atlas Population Mode (font asset > Generation Settings)

| Mode (`AtlasPopulationMode`) | Source font in the build | Glyphs | Use for |
|---|---|---|---|
| `Static` | no reference from the asset | baked only | fixed Latin and digit sets, HUD |
| `Dynamic` | yes (grows the build) | added at runtime | player names, chat, fallbacks |
| `DynamicOS` | no reference; font found on the device | added at runtime | large CJK/emoji last-resort fallback |

- `DynamicOS` depends on the family and style existing on the device; Android fonts differ by vendor
  [unverified]. From code: `TMP_FontAsset.CreateFontAsset(familyName, styleName)`; null if not found.
- Static still ships the source font if anything else references it (legacy `Text`, UI Toolkit,
  Resources, Addressables).

### Clear Dynamic Data On Build

- Per font asset (Dynamic and DynamicOS). Empties character and glyph tables and the atlas before a
  build and when the Editor closes: smaller build, no editor-typed glyphs shipped or committed.
- Default for new assets: TMP Settings > Clear Dynamic Data On Build. The asset property is
  `internal`: script it with `SerializedObject` on `m_ClearDynamicDataOnBuild`.
- Cost: glyphs are rasterized again on the device. Warm up behind the loading screen:
  `font.TryAddCharacters(chars, out string missing)`. To ship baked glyphs, untick it or use Static.

### Include Font Data (font importer, `TrueTypeFontImporter.includeFontData`)

On: the font file is embedded. Off: the device must have the font installed. Do not turn it off to
save size on the source of a `Dynamic` TMP asset (glyphs could not be added) [unverified]; use
`Static` or `DynamicOS`.

### Render mode, sampling size, large text

- `SDFAA`: fast generation, enough in most cases. `SDF8`/`16`/`32`: slower, more accurate
  (`SDF32` for complex or small glyphs). `SMOOTH`/`RASTER`: bitmaps, sharp only near the baked size.
- Large titles: keep SDF. If corners look rounded, make a separate asset with a higher sampling size
  and only the title's characters, padding in proportion (outline width depends on the ratio)
  [unverified]. Do not raise the body font for one title.
- Atlas memory: about 1 byte per texel (1 MB at 1024, 4 MB at 2048, 16 MB at 4096); dynamic atlases
  may keep a CPU copy too [unverified]. Multi Atlas Textures adds textures, hence materials and
  draw calls [unverified].

### Auto Size and counters

- Auto Size lays the text out repeatedly (source caps it at 100 iterations); the manual says to avoid
  it on text that changes often.
- Counters: Auto Size off, size chosen with the widest value ("999,999"); or auto-size once, read
  `fontSize`, disable. Update only when the value changes; `SetText("{0}", value)` skips building a
  string in your code.

## Localization package (`com.unity.localization`, 1.5.x for 6.3)

### Setup

1. Install in Package Manager (name `com.unity.localization`); brings Addressables.
2. Edit > Project Settings > Localization > Create; Add Locale; set Project Locale Identifier.
3. Window > Asset Management > Localization Tables > New Table Collection: `String Table Collection`
   (text) or `Asset Table Collection` (sprites, audio, fonts per locale).
4. TMP text: component context menu > Localize adds `LocalizeStringEvent` (`StringReference`,
   `OnUpdateString`, `RefreshString()` after smart-string arguments change).
5. Preview: Game view Locale drop-down (Preferences > Localization if hidden).

### Startup locale

- Project Settings > Localization > Locale Selectors are queried from the top; the first non-null
  wins: `CommandLineLocaleSelector`, `SystemLocaleSelector`, `SpecificLocaleSelector` (fallback),
  `PlayerPrefLocaleSelector` (saves each change). Put PlayerPref ABOVE System, or the player's choice
  loses to the device language on the next launch.
- Wait before touching locales or showing text:

```csharp
yield return LocalizationSettings.InitializationOperation;
LocalizationSettings.SelectedLocale = LocalizationSettings.AvailableLocales.GetLocale("vi");
```

- Initialize Synchronously blocks the main thread. Preload Behavior: none / selected / selected and
  fallbacks / all; on mobile avoid all. Use `GetLocalizedStringAsync` or `LocalizedString.StringChanged`
  (`-=` in OnDisable); the sync call may block on `WaitForCompletion` if the table is not loaded.

### Editing tables from an editor script

```csharp
var c = LocalizationEditorSettings.GetStringTableCollection("UI");   // UnityEditor.Localization
var table = (StringTable)c.GetTable("en");
table.AddEntry("menu.play", "Play");
EditorUtility.SetDirty(table);             // the values
EditorUtility.SetDirty(table.SharedData);  // the keys; skip it and new keys are lost on reload
AssetDatabase.SaveAssets();
```

- New collection: `LocalizationEditorSettings.CreateStringTableCollection(name, folder)`; new locale
  table: `c.AddNewTable(identifier)`.
- Wiring a component: `ev.StringReference.SetReference("UI", "menu.play")`, add the listener with
  `UnityEventTools.AddPersistentListener` (a runtime `AddListener` is not saved), `SetDirty(ev)`
  [unverified: not compiled].

### Addressables and builds

- Tables are Addressable assets: build Addressables content (Addressables Groups > Build > New Build
  > Default Build Script) before the player, or automate it (unity-assets-build). Stale or missing
  content works in the Editor's Asset Database play mode and fails on device [unverified].
- Default groups include `Localization-Locales` and `Localization-Assets-Shared`. Keep the locale
  and `Preload` labels: runtime preloading queries them.
- Check Addressables > Analyze for the Check Localization rules. Remote groups need a download before
  text appears: keep boot-screen strings local [unverified].
- Localized fonts and sprites in Asset Tables must not also be referenced directly by scenes or
  Resources, or they load regardless of locale and may be duplicated [unverified].
- Android app name and icons per locale are configured in Localization Settings metadata before the
  build.

## Sources

- https://docs.unity3d.com/Packages/com.unity.ugui@2.5/manual/TextMeshPro/FontAssets.html
  (also `FontAssetsDynamicFonts.html`; `@2.0` `FontAssetsProperties.html`, `TMPObjectUIText.html`)
- https://docs.unity.com/en-us/engine/6000.0/script-reference/unityeditor/truetypefontimporter/includefontdata
- https://docs.unity3d.com/Packages/com.unity.localization@1.5/manual/ : `QuickStartGuideWithVariants`,
  `LocalizationSettings`, `LocaleSelector`, `Scripting`, `Addressables`, `Android-App-Localization`
