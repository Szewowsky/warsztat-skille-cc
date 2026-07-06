# warsztat-skille-cc

Dwa gotowe skille do **Claude Code**, rozdane na warsztacie *„Jak tworzyć dobre skille w Claude Code"* dla Operatorów AI. Oba są przenośne, bez zależności zewnętrznych poza tym, co opisano niżej, i działają w dowolnym projekcie.

| Skill | Co robi | Rodzaj |
|-------|---------|--------|
| **`skill-audit`** | Sprawdza **higienę** Twoich plików `SKILL.md` (długość opisu, 3. osoba, `name` = katalog, boilerplate, sync kopii między scope'ami). | jakość / higiena |
| **`snyk-scan`** | Skanuje skilla / paczkę MCP **pod kątem zagrożeń** (prompt injection, kradzież kluczy, złośliwy kod) przez Snyk agent-scan — **zanim** go zainstalujesz. | bezpieczeństwo |

> Dlaczego dwa osobne skille? Bo to dwa różne pytania: **„czy skill jest dobrze napisany"** (higiena — `skill-audit`) i **„czy skill nie próbuje Cię okraść"** (bezpieczeństwo — `snyk-scan`). Nie mieszaj ich.

---

## Szybka instalacja (globalnie, dla wszystkich projektów)

```bash
git clone https://github.com/Szewowsky/warsztat-skille-cc.git
cp -R warsztat-skille-cc/skill-audit ~/.claude/skills/skill-audit
cp -R warsztat-skille-cc/snyk-scan   ~/.claude/skills/snyk-scan
```

Albo po prostu wklej link do tego repo Claude Code i poproś, żeby zainstalował skille lokalnie w projekcie. Pełne warianty (per projekt, przez Claude) w [`INSTALL.md`](INSTALL.md).

**Zanim zainstalujesz cokolwiek z internetu — przeskanuj to.** To repo też. Ironia zamierzona:

```bash
export SNYK_TOKEN=...   # jednorazowo, z https://app.snyk.io/account
bash snyk-scan/scripts/scan.sh https://github.com/Szewowsky/warsztat-skille-cc
```

---

## `skill-audit` — higiena skilli

`description` to jedyny sygnał, po którym Claude decyduje, czy odpalić skilla. Za długi lub zaśmiecony opis = skill przestaje się triggerować. Ten skill mierzy to mechanicznie (deterministyczny skrypt, nie prompt).

```bash
python3 ~/.claude/skills/skill-audit/audit.py            # audyt bieżącego projektu
python3 ~/.claude/skills/skill-audit/audit.py --selftest # samotest na fixture
```

Skanuje `.claude/skills/`, `.agents/skills/`, `plugins/*/skills/`. Zero zależności (sam `python3` z stdlib). Kod wyjścia ≠ 0 gdy są znaleziska. Sprawdza m.in.: długość opisu (cel 200–300 zn.), 3. osobę, `name` = nazwa katalogu, brak cross-ref / „NOT for" / CLI-boilerplate w opisie, bajt-identyczność kopii między scope'ami.

W Claude Code: `/skill-audit` albo „sprawdź opisy skilli".

## `snyk-scan` — skan bezpieczeństwa

Sprawdza, czy skill z internetu nie próbuje Cię okraść. Silnik: `uvx snyk-agent-scan@latest` (Snyk).

**Wymagania (jednorazowo):** `uv` (`brew install uv`) + `SNYK_TOKEN` z https://app.snyk.io/account.

```bash
# lokalny folder ze skillem:
bash ~/.claude/skills/snyk-scan/scripts/scan.sh ~/Downloads/jakis-skill
# albo repo z GitHuba (skrypt sam sklonuje, przeskanuje i posprząta):
bash ~/.claude/skills/snyk-scan/scripts/scan.sh https://github.com/mattpocock/skills
```

Kategorie: **Critical** (prompt injection, malicious code) → nie instaluj · **High** (credential/secret handling) → uważaj · **Medium** (third-party content, dependencies, financial access) → oceń. W Claude Code: „przeskanuj tego skilla" / „sprawdź czy skill jest bezpieczny".

---

## Trzy zasady z warsztatu, na których stoją te skille

1. **`description` = single point of failure** — bez dobrego opisu skill się nie odpali (`skill-audit`).
2. **Kod > prompt dla rzeczy deterministycznych** — oba skille robią robotę skryptem, nie zgadywaniem modelu.
3. **Skille z internetu to wektor ataku** — skanuj przed instalacją, zawsze (`snyk-scan`).

## Licencja

MIT — patrz [`LICENSE`](LICENSE). Rób z tym co chcesz, forkuj, dostosowuj pod siebie.
