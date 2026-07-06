# Skille do rozdania — instalacja

## skill-audit
Sprawdza higienę Twoich plików SKILL.md (opis, 3. osoba, długość, name=katalog,
boilerplate). `description` to jedyny sygnał routingu — zły opis = skill się nie triggeruje.

### Instalacja (globalnie, dla wszystkich projektów)
Skopiuj folder do `~/.claude/skills/`:
```bash
cp -R skill-audit ~/.claude/skills/skill-audit
```

### Użycie
Z korzenia dowolnego projektu (skanuje `.claude/skills/`, `.agents/skills/`, `plugins/*/skills/`):
```bash
python3 ~/.claude/skills/skill-audit/audit.py           # audyt bieżącego projektu
python3 ~/.claude/skills/skill-audit/audit.py --selftest # samotest na fixture
```
Albo przez Claude Code: `/skill-audit` lub „sprawdź opisy skilli".

Zero zależności (sam python3 stdlib). Kod wyjścia ≠ 0 gdy są znaleziska.

### Co sprawdza
- długość opisu (cel 200-300 zn., twardy limit 1024)
- 3. osoba („Generuje…", nie „I help…" / „you can use this to…")
- name = nazwa katalogu (lowercase, bez `claude`/`anthropic`)
- brak cross-ref / „NOT for" / CLI-boilerplate w opisie (to idzie do ciała SKILL.md)
- bajt-identyczność kopii skilla między scope'ami

---

## snyk-scan
Skanuje skilla / paczkę MCP pod kątem zagrożeń (prompt injection, kradzież kluczy,
złośliwy kod) przez Snyk agent-scan — **zanim** go zainstalujesz. To bezpieczeństwo,
nie higiena (od higieny jest `skill-audit`).

### Wymagania (jednorazowo)
- `uv` zainstalowany (`brew install uv`).
- `SNYK_TOKEN` w środowisku — z https://app.snyk.io/account (API Token → KEY).

### Instalacja (globalnie)
```bash
cp -R snyk-scan ~/.claude/skills/snyk-scan
```

### Użycie
```bash
# lokalny folder ze skillem:
bash ~/.claude/skills/snyk-scan/scripts/scan.sh ~/Downloads/jakis-skill
# repo z GitHuba (skrypt sam klonuje, skanuje i sprząta):
bash ~/.claude/skills/snyk-scan/scripts/scan.sh https://github.com/mattpocock/skills
```
Albo przez Claude Code: „przeskanuj tego skilla" / „sprawdź czy skill jest bezpieczny".

### Werdykt
- **Critical** (prompt injection, malicious code) → nie instaluj
- **High** (credential / secret handling) → uważaj
- **Medium** (third-party content, dependencies, financial access) → oceń
