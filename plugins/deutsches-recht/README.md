# Deutsches Recht — vendored Plugin-Marketplace

Vollständige Kopie des Marketplace `klotzkette-german-legal-skills` aus
[Klotzkette/claude-fuer-deutsches-recht](https://github.com/Klotzkette/claude-fuer-deutsches-recht).

| | |
| --- | --- |
| Quelle | `Klotzkette/claude-fuer-deutsches-recht` |
| Commit | `997ec678ea8afdd60e0175c062c29232caf4f7e7` |
| Version | 439.5.1 |
| Plugins | 235 |
| Skills | 26.461 `SKILL.md` |
| Lizenz | Apache-2.0 OR MIT (siehe `LICENSE-APACHE`, `LICENSE-MIT`, `NOTICE`) |

Die Provenienz inklusive Inhalts-Hash steht in `../../skills-lock.json` unter
`marketplaces`.

## Verwendung

Der Marketplace ist in `../../.claude/settings.json` als lokales Verzeichnis
registriert. Es ist kein Netzzugriff nötig — alle Plugins liegen im Repo.

```text
/plugin install zitierweise-deutsches-recht@klotzkette-german-legal-skills
```

`/plugin` listet den Marketplace nach dem Vertrauen des Projektordners
automatisch auf. Bewusst ist **kein** Plugin über `enabledPlugins`
vorab aktiviert: 235 Plugins gleichzeitig bedeuten 26.461 Skills und machen
die Auswahl unbrauchbar. Wer einzelne Plugins dauerhaft aktiv haben will,
ergänzt sie in `../../.claude/settings.json`:

```json
{
  "enabledPlugins": {
    "zitierweise-deutsches-recht@klotzkette-german-legal-skills": true
  }
}
```

## Was nicht mitkopiert wurde

Nur die 235 im Marketplace-Manifest referenzierten Plugin-Verzeichnisse
(221 Wurzelverzeichnisse, da `gerichtsplugins/` und `insolvenzrecht-plugins/`
mehrere Plugins bündeln) sowie Manifest und Lizenzen. Ausgelassen sind die
Testakten (~642 MB Beispielunterlagen), der `skills-index/`, die
Projektdokumentation und die Release-/CI-Dateien des Ursprungsprojekts. Diese
sind für den Betrieb der Plugins nicht erforderlich und im Original
weiterhin abrufbar.

## Aktualisieren

```bash
git clone --depth 1 https://github.com/Klotzkette/claude-fuer-deutsches-recht /tmp/kfdr
# die im Manifest referenzierten Wurzelverzeichnisse plus
# .claude-plugin/marketplace.json und die Lizenzdateien hierher spiegeln,
# danach sourceCommit, sourceVersion, pluginCount, skillCount und
# computedHash in ../../skills-lock.json fortschreiben
```
