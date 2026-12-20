# Auditoria Técnica e de Produto — `diogobronzesilva.com`

**Data da auditoria:** 19 de Dezembro de 2026  
**Repositório analisado:** `/Users/diogosilva/Desktop/Antigravity/WebsitePessoal`  
**Branch / Commit de referência:** `main` @ `6a39764` (alinhado com `origin/main`, 288 ficheiros versionados; 269 ficheiros públicos em `dist/`)  
**Âmbito:** Revisão de leitura exclusiva (nenhum ficheiro de código ou conteúdo foi alterado).

> **Nota operacional prévia:** A diretriz global do ambiente referencia `/Users/diogosilva/Desktop/Antigravity/WebsitePessoal-v2` (existente no disco), mas o workspace ativo e o `AGENTS.md` local apontam para `/Users/diogosilva/Desktop/Antigravity/WebsitePessoal`. Esta auditoria incidiu integralmente sobre o repositório ativo.

---

## Resumo do Estado de Base

Os testes e validadores existentes passam integralmente:
- `python3 -m unittest discover -s scripts -p "test_site_seo.py"` — **44/44 OK** (0,04s).
- `python3 scripts/check_site.py` — **OK** (9 grupos de verificação).
- `python3 scripts/check_pages_output.py` — **OK** (269 ficheiros públicos em `dist/`, correspondência byte-a-byte).
- Sem dependências externas no build editorial (Python stdlib apenas), sem inline styles, sem event handlers inline e sem `TODO`/`FIXME`/`HACK` esquecidos no código.

Apesar de a base estática estar limpa e bem protegida nos invariantes já automatizados, a auditoria identificou **problemas reais de peso morto em produção (~16,2 MB órfãos), cache imutável sem versionamento, código e marcação legada quebrada no VitaChart, lacunas de acessibilidade (WCAG AA e ARIA), acoplamento frágil de fontes/CSS e desvios de higiene operacional e documental**.

---

## 1. Saúde Técnica e Build

### 1.1. 72 capturas de ecrã órfãs em `vitachart/screenshots/` publicadas em `dist/` (16,11 MB — ~65% do site)
- **Ficheiros afetados:** `vitachart/screenshots/{en,es,fr,pt}/*` (72 ficheiros: `.jpg`, `.png`, `proveniencia.json`, `proveniencia-build27.json`) e `scripts/build_pages.py` (linha 18).
- **Gravidade:** Alto
- **Esforço estimado:** Rápido
- **Diagnóstico:** A PR #103 (`a946eda`) limpou demos antigas, mas deixou intacta a pasta `vitachart/screenshots/`. Nenhuma página HTML, folha de estilos ou script referencia `/vitachart/screenshots/`. Ainda assim, `build_pages.py` copia recursivamente toda a pasta `vitachart/` para `dist/`, publicando **16,11 MB** de ficheiros inúteis (incluindo PNGs de 711–795 KB e JSONs internos de proveniência) num artefacto total de ~24,9 MB.
- **Solução recomendada:** Remover `vitachart/screenshots/` do repositório (ou movê-la para arquivo fora do repo) e excluir explicitamente metadados/artefactos internos em `scripts/build_pages.py` e `scripts/check_pages_output.py`.

### 1.2. CSS imutável (1 ano) servido sem parâmetro `?v=` de invalidação de cache
- **Ficheiros afetados:** `_headers` (linhas 13–14), `projects/vitachart/index.html`, `projects/vitachart/pt/index.html`, `projects/vitachart/es/index.html`, `projects/vitachart/fr/index.html`, `scripts/check_site.py` (linhas 457–471).
- **Gravidade:** Alto
- **Esforço estimado:** Rápido
- **Diagnóstico:** `_headers` aplica `Cache-Control: public, max-age=31536000, immutable` a `/assets/css/*`. Porém, `/assets/css/vitachart-methods.css` é carregado sem `?v=` nas quatro páginas de `projects/vitachart/`. `check_site.py` apenas valida `?v=` em `site.css`, deixando os restantes CSS sem cobertura. Qualquer alteração futura a `vitachart-methods.css` ficará presa em cache nos navegadores durante 1 ano.
- **Solução recomendada:** Adicionar `?v=` a `vitachart-methods.css` nas 4 páginas e alargar `scripts/check_site.py` para exigir `?v=` em **todas** as folhas de estilo sob `/assets/css/`.

### 1.3. Ficheiros órfãos adicionais e metadados de build expostos em `dist/`
- **Ficheiros afetados:**
  - `assets/img/og/o-que-permanece-quando-o-mundo-muda.jpg` (55 KB — slug antigo da nota renomeada para `what-remains-when-the-world-turns`).
  - `assets/img/vitachart-report-47.webp` (apenas referenciado dentro do JSON morto `#vitachart-samples`, nunca renderizado em `<img>`).
  - `assets/favicon-48.png` (não referenciado em nenhum HTML nem manifesto).
  - `vitachart/app/_headers` (ignorado pelo Cloudflare Pages, que apenas lê `_headers` na raiz, e exposto publicamente como ficheiro estático).
  - `brand/diogo-bronze-silva.svg` e `brand/monograma-ds.svg` (não referenciados; corretamente excluídos de `dist/`).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:** Acumulação de artefactos sem consumidor ativo que aumentam ruído de manutenção e superfície publicada desnecessária. Além disso, `build_pages.py` usa `shutil.copytree` sem `ignore=shutil.ignore_patterns('.DS_Store')`, podendo incluir ficheiros de sistema macOS em builds locais.
- **Solução recomendada:** Remover os ficheiros órfãos de `assets/`, remover `vitachart/app/_headers` (consolidando quaisquer regras necessárias no `_headers` da raiz) e adicionar um filtro `ignore` em `scripts/build_pages.py` + verificação de assets não referenciados em `scripts/check_site.py`.

### 1.4. ~500 linhas de CSS morto e variável indefinida em `assets/css/site.css`
- **Ficheiros afetados:** `assets/css/site.css` (linhas 410–452 `.rooms`/`.room*`, linha 374 `.hero__greeting`, linha 578 `.entry__label`, linhas 1090–1578 `.demo-*`/`.gallery-*`/`.phone-mockup`, linha 69 `--step`, linha 1482 `var(--paper-warm)`).
- **Gravidade:** Médio
- **Esforço estimado:** Médio
- **Diagnóstico:** Das 170 classes definidas em `site.css`, **53 classes estão completamente sem uso** (sobretudo a versão anterior da página de demonstração e galeria do VitaChart e os antigos `.rooms` da Home). A linha 1482 referencia `var(--paper-warm)`, variável inexistente em `:root`; `--step` (linha 69) nunca é usada. Isto aumenta o CSS crítico descarregado em todas as 53 páginas do site.
- **Solução recomendada:** Purgar os blocos órfãos em `site.css` (depois de resolver a secção legada em `vitachart/index.html`, ponto 2.2), remover `--step` e `var(--paper-warm)`, e incrementar `?v=` do `site.css`.

### 1.5. Bloco JSON morto (~55 KB) e fallback legado inoperacional nas páginas `/vitachart/`
- **Ficheiros afetados:** `vitachart/index.html` (linhas 219–425), `vitachart/pt/index.html` (linha 222), `vitachart/es/index.html` (linha 222), `vitachart/fr/index.html` (linha 222).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:**
  - Todas as 4 páginas de `/vitachart/` incorporam `<script type="application/json" id="vitachart-samples">` (~13,75 KB por página, ~55 KB no total) que **não é lido por nenhum script** (`vitachart-demo.js` já não consome este elemento).
  - Apenas `vitachart/index.html` mantém um `<details class="demo-static-fallback">` de 200 linhas herdado da demo antiga, com controlos `hidden`, 28 botões `disabled`, e texto de ajuda a instruir *"Choose a day, or use the arrow keys within the chart"* — funcionalidade que deixou de existir. As versões PT/ES/FR já não incluem este bloco.
- **Solução recomendada:** Remover `#vitachart-samples` das 4 páginas e eliminar o `<details class="demo-static-fallback">` quebrado de `vitachart/index.html` (mantendo apenas os links limpos para os PDFs de exemplo de 28 e 47 dias, como nas versões PT/ES/FR).

### 1.6. `notes/_template.html` dessincronizado dos requisitos do validador
- **Ficheiros afetados:** `notes/_template.html` (linhas 42, 61).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** O molde local de novas notas não inclui `"keywords"` no JSON-LD `BlogPosting` (obrigatório em `scripts/check_site.py` linha 982), define `"wordCount": 0` e omite `aria-current="location"` no item `Notes` da navegação. Qualquer nova nota criada a partir do molde falha imediatamente `check_site.py`.
- **Solução recomendada:** Atualizar `notes/_template.html` com `"keywords": "KEYWORDS OF THIS NOTE"` e `aria-current="location"` em `/notes/`.

### 1.7. Branch local/remota já integrada ainda por limpar e `generate_project_cards.py` acoplado ao macOS
- **Ficheiros afetados:** Branch `chore/clean-old-vitachart-demos` (`596aebd`, já integrada via squash na PR #103 `a946eda`); `scripts/generate_project_cards.py` (linhas 10–11, 37).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** A branch `chore/clean-old-vitachart-demos` permanece ativa localmente e em `origin` apesar de já ter sido integrada. `generate_project_cards.py` usa caminhos fixos de fontes macOS (`/System/Library/Fonts/Supplemental/Georgia.ttf` e `Arial.ttf`) em vez das fontes oficiais do site e usa `assert` para validar largura de texto.
- **Solução recomendada:** Remover a branch já integrada (`main` única branch permanente, conforme `OPERATIONS.md`) e, se `generate_project_cards.py` continuar em uso, substituir `assert` por validação explícita com erro legível.

---

## 2. Qualidade e Arquitetura

### 2.1. Acoplamento frágil de `vitachart.css` a nomes com hash de Vite e duplicação de fontes
- **Ficheiros afetados:** `assets/css/vitachart.css` (linhas 1–4), `assets/css/vitachart-apoio.css` (linhas 1–15), `assets/fonts/cormorant-garamond-latin-400-normal.woff2`, `assets/fonts/plus-jakarta-sans-latin-400-normal.woff2`, `vitachart/app/assets/*`.
- **Gravidade:** Alto
- **Esforço estimado:** Médio
- **Diagnóstico:**
  - `assets/css/vitachart.css` referencia diretamente ficheiros com hash gerados pelo build Vite da app (`/vitachart/app/assets/plus-jakarta-sans-latin-400-normal-Dhut76fR.woff2`, etc.). Qualquer futura atualização do bundle em `/vitachart/app/` que altere os hashes partirá silenciosamente a tipografia das 4 páginas `/vitachart/`, porque `scripts/check_site.py` só valida `@font-face` de `site.css`.
  - Em paralelo, `assets/fonts/` guarda cópias byte-a-byte idênticas das mesmas fontes (`cormorant-garamond-latin-400-normal.woff2` = 22.876 B; `plus-jakarta-sans-latin-400-normal.woff2` = 11.816 B) para `vitachart-apoio.css`.
- **Solução recomendada:** Centralizar os pesos necessários de Cormorant Garamond e Plus Jakarta Sans (incluindo peso 600/700 reais) em `/assets/fonts/` com nomes estáveis (ou desacoplar explicitamente com verificação automática em `check_site.py` para **todos** os ficheiros CSS em `assets/css/`).

### 2.2. Colisão de seletores globais não encapsulados em `assets/css/vitachart-apoio.css`
- **Ficheiros afetados:** `assets/css/vitachart-apoio.css` (linhas 39–103, 288–357) e `vitachart/apoio/{,en/,es/,fr/}index.html`.
- **Gravidade:** Médio
- **Esforço estimado:** Médio
- **Diagnóstico:** As páginas de apoio carregam `site.css` seguido de `vitachart-apoio.css`. Ao contrário de `vitachart.css` (bem encapsulado sob `.vc-*` e `.vitachart-marketing`), `vitachart-apoio.css` redefine seletores globais (`body`, `a`, `h1`, `h2`, `h3`, `p`, `ol`, `li`, `details`, `summary`, `.hero`, `.contact`, `a:focus-visible`). Isto cria dependência frágil na ordem de cascata face à `.masthead` e `.colophon` partilhadas.
- **Solução recomendada:** Encapsular `vitachart-apoio.css` sob `.vitachart-support` / `.wrap` (à imagem de `vitachart.css`), protegendo a `.masthead` e a `.colophon` contra sobreposições globais.

### 2.3. Duplicação manual de estrutura HTML em 53 ficheiros estáticos
- **Ficheiros afetados:** Todos os 53 ficheiros `.html` fora de `vitachart/app/`.
- **Gravidade:** Médio
- **Esforço estimado:** Longo
- **Diagnóstico:** Cabeçalho (`<head>` com ícones, OG, preloads e JSON-LD `#person`), navegação (`.masthead`), formulário de newsletter (25+ ocorrências) e rodapé (`.colophon`) são mantidos manualmente por cópia em 53 ficheiros HTML. Isto já provocou derivas concretas detetadas nesta auditoria: `vitachart/pt/index.html` com Breadcrumbs em inglês, `vitachart/apoio/` sem preloads, `vitachart/index.html` divergente de `pt/es/fr`, e `notes/_template.html` desatualizado.
- **Solução recomendada:** Não é obrigatório introduzir um framework pesado (para preservar a filosofia leve e sem dependências npm), mas um pequeno gerador/compilador de parciais em Python stdlib (ex.: incluir `header`/`footer`/`person-jsonld` ou gerar HTML a partir de parciais + validação em `build_pages.py`) reduziria drasticamente o risco de deriva sem sacrificar simplicidade nem tempo de build.

### 2.4. JavaScript defensivo, escopo global e acessibilidade em `notes-filter.js`, `note-share.js` e `vitachart-demo.js`
- **Ficheiros afetados:** `assets/js/notes-filter.js` (linhas 1–48), `assets/js/note-share.js` (linhas 1–23), `assets/js/vitachart-demo.js` (linhas 10–26).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:**
  - `notes-filter.js` e `note-share.js` não usam IIFE (declaram `filters`, `status`, `copy`, `url`, etc. no escopo léxico global, ao contrário de `vitachart-demo.js`) e não fazem guarda contra `null` nos `querySelector` (`filters`, `share`, `link[rel="canonical"]`, `.entry__title`, `.entry__dek`).
  - `notes-filter.js` atualiza `status.textContent` (`role="status"`) a cada tecla pressionada no campo de pesquisa (`input`), sem *debounce*, o que faz leitores de ecrã anunciarem o contador a cada carácter digitado. Também não oferece botão de limpar filtros nem sincronização com query string.
  - `note-share.js` atribui `status.textContent = copy.dataset.copied` sem limpar previamente nem após temporizador; cliques repetidos não voltam a ser anunciados por tecnologias de apoio.
  - `vitachart-demo.js` faz guarda para `frame`, mas acede diretamente a `method.value` e `language.value` sem verificar se os elementos existem.
- **Solução recomendada:** Envolver `notes-filter.js` e `note-share.js` em IIFEs com guardas `null`, aplicar um *debounce* curto (~250 ms) apenas na atualização da live region `role="status"` de `notes-filter.js`, e limpar/repor o texto de confirmação em `note-share.js` antes de o definir.

### 2.5. Cobertura parcial nos scripts de validação (`check_site.py` e `check_production.py`)
- **Ficheiros afetados:** `scripts/check_site.py` (linhas 457–471, 767–792), `scripts/check_production.py` (linhas 145–173, 240–248, 291–296).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:**
  - `check_site.py` só verifica `@font-face` em `site.css` (ignorando `vitachart.css` e `vitachart-apoio.css`), só verifica `?v=` em `site.css`, e não verifica IDREFs quebrados de `aria-labelledby`/`aria-describedby`/`aria-controls`.
  - `check_site.py` (linha 781) e `check_production.py` (linha 241) validam a proteção `email_off` explicitamente apenas em `/contact/` e `/work/`, omitindo `/contact/pt/` e `/work/pt/`.
  - `check_production.py` (linha 292) tem `p=none` codificado como estado esperado de DMARC, o que obrigará a alterar o script assim que a política evoluir para `p=quarantine`/`p=reject`.
- **Solução recomendada:** Estender `check_site.py` para validar todos os CSS em `assets/css/` (`?v=` e `@font-face`), todos os `aria-*` IDREFs e as rotas `/pt/`.

---

## 3. Web, Performance, SEO e Acessibilidade

### 3.1. Falhas de contraste WCAG AA (< 4.5:1) nas páginas VitaChart e Apoio
- **Ficheiros afetados:** `assets/css/vitachart-apoio.css` (linhas 23–24, 49–50, 208–215), `assets/css/vitachart.css` (linhas 38, 42, 49).
- **Gravidade:** Alto
- **Esforço estimado:** Rápido
- **Diagnóstico:** Medição exata de rácio de contraste (WCAG 2.1/2.2 exige ≥ 4.5:1 para texto normal):
  - `--terracota` (`#B86B52`) sobre `--linho` (`#FAF7F2`): **3,73:1** (**FALHA AA**) — usado em **todos os links `a`** de `vitachart-apoio.css` (13–15px) e nos numeradores `.vc-tour-number` / `.vc-benefit-mark` (0,7rem) de `vitachart.css`.
  - `--terracota` (`#B86B52`) sobre branco (`#FFFFFF`): **3,99:1** (**FALHA AA**) — usado em links dentro dos cartões `.surface-card` em `/vitachart/apoio/`.
  - `--salva` (`#5B8266`) sobre `#FFFFFF` (**4,35:1**) e sobre `#FAF7F2` (**4,07:1**) (**FALHA AA**) — usado em `.saved` (13–15px) em `/vitachart/apoio/`.
  - (Nota positiva: no site principal `site.css`, todos os tokens passam AA/AAA: `--ink` 17,02:1, `--ink-soft` 7,35:1, `--ink-faint` 4,84:1, `--bronze` 4,78:1.)
- **Solução recomendada:** Escurecer os tons de texto/link no VitaChart para valores que cumpram ≥ 4,5:1 (por exemplo, `#9A513A` para terracota de texto → ~5,2:1 sobre `#FAF7F2`, alinhado com `.vc-primary` que já usa `#A65C44`; e `#466950` para `--salva` → ~5,6:1 sobre `#FAF7F2`).

### 3.2. `aria-labelledby="benefits-title"` quebrado nas 4 páginas `/vitachart/`
- **Ficheiros afetados:** `vitachart/index.html` (linhas 202–203), `vitachart/pt/index.html` (linhas 203–204), `vitachart/es/index.html` (linhas 203–204), `vitachart/fr/index.html` (linhas 203–204).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:** `<section class="vc-benefits" aria-labelledby="benefits-title">` referencia um `id="benefits-title"` que não existe no `<h2>` filho. A secção fica sem nome acessível em leitores de ecrã.
- **Solução recomendada:** Adicionar `id="benefits-title"` ao `<h2>` dentro de `.vc-benefits-heading` nas 4 páginas e adicionar validação de IDREFs em `scripts/check_site.py`.

### 3.3. Peso excessivo e subotimização de fontes e imagens
- **Ficheiros afetados:**
  - `assets/fonts/newsreader-italic.woff2` (147 KB, sem `unicode-range` em `site.css` linhas 44–50) e `assets/fonts/newsreader-regular.woff2` (132 KB) — preloaded em 49 páginas (~302 KB no caminho crítico), incluindo páginas sem qualquer itálico (`/contact/`, `/vitachart/`, `404.html`).
  - `vitachart/apoio/{,en/,es/,fr/}index.html` — 0 `<link rel="preload">` de fontes.
  - `assets/css/site.css` (linha 1630: `.hero__actions a:first-child { font-weight: 600; }`) e `assets/css/vitachart-apoio.css` (usa `font-weight: 700` com apenas peso `400` carregado) — **violação da regra editorial de pesos reais (`AGENTS.md`)**, provocando *faux-bold* sintético.
  - `assets/img/og/even-a-castle-in-the-sky-needs-roots.jpg` (**404,4 KB**) — usado tanto como `og:image` (ultrapassa o limite de 300 KB do WhatsApp para pré-visualizações sociais) como inline na nota, sem alternativa `.webp`.
  - `assets/img/notes/o-que-permanece-quando-o-mundo-muda/*.webp` — 5 imagens somando **2,12 MB** (307–488 KB cada) carregadas numa única nota sem `srcset`/`sizes` responsivos.
  - `vitachart/app/sw.js` (linha 3) — faz precache de 15 ficheiros `.woff` legados (~350 KB) em simultâneo com `.woff2` em todos os navegadores modernos.
- **Gravidade:** Médio
- **Esforço estimado:** Médio
- **Diagnóstico:** Desperdício significativo de largura de banda no carregamento inicial e em partilhas sociais, além de síntese artificial de negritos.
- **Solução recomendada:**
  1. Subsettar `newsreader-italic.woff2` (latin + latin-ext) e remover o `<link rel="preload">` de `newsreader-italic.woff2` em páginas sem itálico (e em `/vitachart/`, onde o corpo usa Cormorant/Plus Jakarta).
  2. Ajustar `.hero__actions a:first-child` para `font-weight: 500` (peso real suportado) e carregar o peso `600`/`700` real em `vitachart-apoio.css`.
  3. Recomprimir `assets/img/og/even-a-castle-in-the-sky-needs-roots.jpg` para < 150 KB (e servir `.webp` no corpo do artigo) e otimizar os 5 `.webp` de `o-que-permanece-quando-o-mundo-muda` para ~120–180 KB cada.

### 3.4. Inconsistências de SEO técnico: Breadcrumbs, `hreflang`, Privacy indexável e títulos/descrições longos
- **Ficheiros afetados:**
  - `vitachart/pt/index.html` (linhas 93–104): `BreadcrumbList` em JSON-LD usa nomes em português (`Início`, `Projetos`), mas aponta para URLs em inglês (`/` e `/projects/` em vez de `/pt/` e `/projects/pt/`).
  - `projects/bronze-clinical/index.html` (`<html lang="en-GB">` vs `hreflang="en"`), `projects/vitachart/index.html` e `vitachart/index.html` (`<html lang="en">` vs `hreflang="en-GB"`).
  - `vitachart/apoio/index.html` (PT) liga para `/vitachart/app/privacy.html` (bloqueado em `robots.txt` e com `X-Robots-Tag: noindex, nofollow`, fora da shell do site), enquanto `vitachart/pt/index.html` liga para `/vitachart/privacy/` (página pública indexável). As versões EN/ES/FR de `/vitachart/` também ligam para `/vitachart/app/privacy-*.html` em vez de páginas sob `/vitachart/privacy/`.
  - `vitachart/app/index.html` (linhas 2 e 14): `<html lang="en">` com `<title>` em português (`VitaChart • Fertilidade Natural & Saúde Feminina`).
  - Meta descriptions acima dos ~160 caracteres (sujeitas a truncagem em SERP) em 5 notas: `from-company-towns-to-flexible-benefits` (235 ch), `from-company-towns-to-flexible-benefits/pt/` (241 ch), `giving-the-client-the-tools-to-decide` (203 ch), `the-end-of-the-information-broker` (182 ch), `parenthood-teaches-you-about-people` (166 ch), e títulos > 70 ch em 4 páginas.
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:** Sinais mistos de idioma e experiência inconsistente ao abrir a política de privacidade a partir de `/vitachart/apoio/` vs `/vitachart/pt/`.
- **Solução recomendada:** Corrigir os URLs de `BreadcrumbList` em `vitachart/pt/index.html`, uniformizar `lang` vs `hreflang`, apontar `/vitachart/apoio/` (PT) para `/vitachart/privacy/` (e ponderar versões EN/ES/FR de `/vitachart/privacy/`), e encurtar as 5 meta descriptions mais extensas para 135–155 caracteres.

### 3.5. Conformidade pendente com a nova regra editorial de maiúsculas em datas e estações (`AGENTS.md`)
- **Ficheiros afetados:**
  - `pt/index.html` e `notes/pt/index.html` (`outono`)
  - `index.html` e `notes/index.html` (`autumn`)
  - `notes/escassez-de-trabalhadores-qualificados/index.html` (`agosto`)
  - `notes/a-impossibilidade-de-separar-costumes-e-economia/index.html` e `notes/rumo-ao-deserto/index.html` (`domingo`)
  - `notes/the-wisdom-of-a-second-breakfast/index.html` (`winter`, `autumn`) e `notes/what-remains-when-the-world-turns/index.html` (`autumn`)
  - `vitachart/privacy/index.html` (`novembro`)
  - `README.md` e `OPERATIONS.md` (várias datas com meses em minúsculas).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** A alteração local pendente em `AGENTS.md` introduziu a regra transversal de maiúsculas iniciais para dias da semana, meses e estações do ano (PT e EN), ainda não refletida nas páginas listadas.
- **Solução recomendada:** Atualizar as ocorrências identificadas em conjunto com o commit da regra em `AGENTS.md` (confirmando se as referências literárias em prosa — como "domingo" ou "autumn" — também devem ser capitalizadas segundo o critério editorial).

### 3.6. Anel de foco (`:focus-visible`) fino e inconsistente
- **Ficheiros afetados:** `assets/css/site.css` (linhas 135–138).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** `:focus-visible` usa `outline: 1px solid var(--bronze)` (enquanto `vitachart.css` e `vitachart-apoio.css` usam `3px`). Um contorno de `1px` em bronze (#8A6A3C) fica abaixo da recomendação WCAG 2.2 de perímetro mínimo de `2px` para visibilidade clara na navegação por teclado.
- **Solução recomendada:** Aumentar para `outline: 2px solid var(--bronze); outline-offset: 3px;`.

---

## 4. Segurança e Boas Práticas

### 4.1. Ficheiro pessoal não versionado na raiz do repositório (`Diogo_Bronze_Silva_CV_Account_Executive.pdf`) e email pessoal em documento local
- **Ficheiros afetados:** `Diogo_Bronze_Silva_CV_Account_Executive.pdf` (untracked na raiz, 90,7 KB); `ANTIGRAVITY_HANDOFF.md` (linha 326, excluído localmente via `.git/info/exclude`, mas contém `diogobronzesilva@gmail.com`).
- **Gravidade:** Alto (risco operacional de exposição de PII em repositório GitHub)
- **Esforço estimado:** Rápido
- **Diagnóstico:** O PDF do CV encontra-se solto na raiz do repositório sem regra em `.gitignore`. Um `git add .` ou `git add -A` acidental publicaria o CV (e eventuais dados pessoais como telefone/morada) no histórico Git do repositório. Além disso, `ANTIGRAVITY_HANDOFF.md` contém o endereço de encaminhamento privado `diogobronzesilva@gmail.com`, contrariando a regra explícita de `README.md` e `OPERATIONS.md` (embora hoje esteja protegido por `.git/info/exclude`, essa exclusão é apenas local).
- **Solução recomendada:** Mover `Diogo_Bronze_Silva_CV_Account_Executive.pdf` para fora do diretório do repositório imediatamente e remover o endereço Gmail pessoal de `ANTIGRAVITY_HANDOFF.md` (substituindo por «caixa pessoal Gmail»).

### 4.2. DMARC ainda em modo de monitorização (`p=none`) há ~3 meses
- **Ficheiros afetados:** DNS público (`_dmarc.diogobronzesilva.com`), `OPERATIONS.md` (linha 94), `scripts/check_production.py` (linhas 291–296).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido (operação em painel Cloudflare + atualização do script)
- **Diagnóstico:** `p=none` foi ativado em 28 de Setembro de 2026 com plano explícito de revisão ao fim de algumas semanas. Em 19 de Dezembro de 2026, o domínio continua sem proteção ativa contra *spoofing* de email (`quarantine` ou `reject`).
- **Solução recomendada:** Rever os relatórios DMARC acumulados na Cloudflare; estando o alinhamento SPF/DKIM do Resend (e Buttondown, se aplicável) confirmado, promover `_dmarc` para `p=quarantine` (e posteriormente `p=reject`) e atualizar `OPERATIONS.md` e `scripts/check_production.py`.

### 4.3. Endurecimento de cabeçalhos HTTP e CSP em `_headers`
- **Ficheiros afetados:** `_headers` (linhas 1–27).
- **Gravidade:** Médio
- **Esforço estimado:** Rápido
- **Diagnóstico:**
  - `Content-Security-Policy` inclui `style-src 'self' 'unsafe-inline'` globalmente em `/*`, apesar de as 53 páginas editoriais terem **zero** estilos inline (apenas `/vitachart/app/` poderá necessitar de `'unsafe-inline'` para estilos dinâmicos React).
  - Faltam cabeçalhos de isolamento modernos: `Cross-Origin-Opener-Policy: same-origin-allow-popups` (compatível com `<form target="_blank">` da Buttondown) e `Cross-Origin-Resource-Policy: same-origin`.
  - `/assets/js/*` não tem regra explícita de cache em `_headers` (recebe `max-age=0, must-revalidate` mesmo quando versionado como `vitachart-demo.js?v=20261120-3`).
- **Solução recomendada:** Restringir `style-src 'self'` nas páginas editoriais (mantendo `'unsafe-inline'` apenas em `/vitachart/app/*` se necessário), adicionar `COOP`/`CORP` e definir política de cache imutável para `/assets/js/*` acompanhada de `?v=` obrigatório em todos os scripts.

### 4.4. Formulários `<form target="_blank">` sem `rel="noopener"`
- **Ficheiros afetados:** 25+ páginas com formulário Buttondown (`index.html`, `pt/index.html`, `notes/index.html`, `notes/pt/index.html`, `notes/*/index.html`, `notes/_template.html`).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** Todos os links `<a>` com `target="_blank"` têm `rel="noopener"` (validado por `check_site.py`), mas os `<form action="https://buttondown.com/..." target="_blank">` não incluem `rel="noopener"`. Em alguns motores/versões de navegador, `form[target="_blank"]` não aplica `noopener` implicitamente como `a[target="_blank"]`.
- **Solução recomendada:** Adicionar `rel="noopener"` nos `<form ... target="_blank">` e incluir essa verificação em `scripts/check_site.py`.

### 4.5. Pinning inconsistente de GitHub Actions (supply chain)
- **Ficheiros afetados:** `.github/workflows/site-checks.yml` (linhas 55, 59), `.github/workflows/production-audit.yml` (linhas 23, 28).
- **Gravidade:** Baixo
- **Esforço estimado:** Rápido
- **Diagnóstico:** `actions/github-script` está fixado por commit SHA completo (`ed597411...`), mas `actions/checkout@v7` e `actions/setup-python@v7` usam tags mutáveis.
- **Solução recomendada:** Fixar `actions/checkout` e `actions/setup-python` pelo respetivo commit SHA completo (mantendo `# v7` em comentário) nos dois workflows.

---

## 5. Estado Funcional (Código e Histórico Recente)

Com base nos últimos 20 commits (`fba061b` → `6a39764`, de Novembro de 2026) e no estado atual da árvore de trabalho:

### O que está completo e estável
1. **Reorganização editorial bilingue EN / PT-PT (PRs #97, #98, #100, #101):**
   - Estrutura completa em EN e PT para Home, Work, Projects, Notes, Contact e todas as 4 páginas de detalhe de projeto (`vitachart`, `bronze-art-galleries`, `bronze-clinical`, `cutline`).
   - Navegação estabilizada (`scrollbar-gutter: stable`, indicador `[aria-current]` fora do fluxo, seletor `EN / PT` responsivo com alvos ≥ 44×44 px).
2. **Biblioteca de Notas e distribuição técnica (PRs #100, #104, #105):**
   - 21 ensaios publicados (mais 1 tradução PT dedicada em `from-company-towns-to-flexible-benefits/pt/`), filtros progressivos por tema/idioma e pesquisa em `/notes/` e `/notes/pt/`, leituras relacionadas e botão «Copiar ligação».
   - Paridade validada entre `sitemap.xml` (51 URLs), `feed.xml` (21 itens), `llms.txt`, `llms-full.txt`, `robots.txt` e JSON-LD `#person`/`BlogPosting`.
3. **Demonstração interativa VitaChart 1.3.2 (PRs #94–#96, #103):**
   - App embebida (build 39, Creighton e Billings separados) com controlos sincronizados via `postMessage` em 4 idiomas (`en`, `pt`, `es`, `fr`) e páginas de guia/apoio em 4 idiomas.
4. **Pipeline de CI e auditoria semanal com orçamento 0 USD (PRs #44, #54):**
   - `site-checks.yml` distingue alterações puramente documentais de código e valida `dist/` antes do merge; `production-audit.yml` corre semanalmente às Segundas-feiras.

### O que está inacabado, pendente ou dessincronizado
1. **Limpeza incompleta do legado do VitaChart (após PR #103):**
   - Ficaram por remover `vitachart/screenshots/` (16,11 MB), `#vitachart-samples` (~55 KB em 4 HTML), `.demo-static-fallback` em `vitachart/index.html`, ~500 linhas de CSS morto em `site.css`, `vitachart/app/_headers` e a branch já integrada `chore/clean-old-vitachart-demos`.
2. **Alteração local não submetida em `AGENTS.md` e propagação da regra:**
   - A nova regra de maiúsculas em datas/estações está apenas em `AGENTS.md` (não commitada) e ainda não foi aplicada às 10 páginas HTML e aos documentos Markdown com meses/dias/estações em minúsculas.
3. **Documentação operacional desatualizada face ao código:**
   - `README.md` ainda refere *"21 de Novembro de 2026"*, commit `325449c` (PR #101), *"50 HTML"* (são 53) e *"mantendo apenas as três notas publicadas mais recentes"* na Home (o código e `check_site.py` mantêm **4** notas).
   - `OPERATIONS.md` está datado de 23 de Outubro de 2026 e não regista as PRs #85–#105 nem a revisão de DMARC prevista para Novembro/Dezembro.
4. **Cobertura bilingue das Notas e Privacidade do VitaChart:**
   - Das 21 notas publicadas, apenas 1 (`from-company-towns-to-flexible-benefits`) tem versão bilingue EN + PT; 15 existem apenas em EN e 5 apenas em PT (comportamento previsto pelo filtro de idioma, mas vale confirmar se novas notas estratégicas seguirão sempre o modelo bilingue da PR #105).
   - `/vitachart/privacy/` só existe em PT na shell do site; EN/ES/FR remetem para `/vitachart/app/privacy-*.html` (`noindex`).
5. **Ficheiro local fora de sítio:**
   - `Diogo_Bronze_Silva_CV_Account_Executive.pdf` permanece na raiz do repositório sem `.gitignore`.

---

## Plano de Ação Priorizado

### Fase A — Correções Críticas e Quick Wins (Alto Impacto, Baixo Esforço)
1. **Higiene imediata de privacidade/repositório:** Retirar `Diogo_Bronze_Silva_CV_Account_Executive.pdf` da raiz do repositório e redigir `diogobronzesilva@gmail.com` em `ANTIGRAVITY_HANDOFF.md`.
2. **Eliminar 16,11 MB de ficheiros órfãos em produção:** Remover `vitachart/screenshots/`, `vitachart/app/_headers`, `assets/img/og/o-que-permanece-quando-o-mundo-muda.jpg`, `assets/img/vitachart-report-47.webp` e `assets/favicon-48.png`.
3. **Corrigir cache imutável sem `?v=`:** Adicionar `?v=` a `vitachart-methods.css` nas 4 páginas de `projects/vitachart/` e alargar a validação em `scripts/check_site.py` a todos os CSS em `/assets/css/`.
4. **Corrigir acessibilidade WCAG AA e ARIA no VitaChart:**
   - Adicionar `id="benefits-title"` ao `<h2>` nas 4 páginas `/vitachart/`.
   - Ajustar `--terracota` e `--salva` de texto em `vitachart-apoio.css` e `vitachart.css` para ≥ 4,5:1.
5. **Remover legado morto nas páginas `/vitachart/`:** Apagar `<script id="vitachart-samples">` das 4 páginas e o `<details class="demo-static-fallback">` quebrado de `vitachart/index.html`.
6. **Corrigir SEO imediato:** Alinhar `BreadcrumbList` de `vitachart/pt/index.html` para `/pt/` e `/projects/pt/`, corrigir `lang` vs `hreflang` nas 3 páginas sinalizadas, e apontar `/vitachart/apoio/` (PT) para `/vitachart/privacy/`.
7. **Limpar branch obsoleta:** Apagar `chore/clean-old-vitachart-demos` (local e remota).

### Fase B — Melhorias Estruturais e Otimizações
1. **Desacoplar fontes do VitaChart e corrigir pesos sintéticos:** Colocar os pesos reais de Cormorant Garamond e Plus Jakarta Sans (400 e 600/700) em `/assets/fonts/`, remover referências a hashes Vite em `vitachart.css`, corrigir `.hero__actions a:first-child` para `font-weight: 500`, e encapsular `vitachart-apoio.css` sob `.vitachart-support`.
2. **Purgar CSS morto em `assets/css/site.css`:** Remover as ~500 linhas de classes não usadas (`.demo-*`, `.gallery-*`, `.phone-mockup`, `.rooms`, `--step`, `var(--paper-warm)`) e atualizar `?v=`.
3. **Otimizar fontes e imagens pesadas:**
   - Subsettar `newsreader-italic.woff2` (147 KB) com `unicode-range` e remover o preload de itálico em páginas que não usam itálico.
   - Recomprimir `assets/img/og/even-a-castle-in-the-sky-needs-roots.jpg` (< 150 KB) e os 5 `.webp` de `o-que-permanece-quando-o-mundo-muda` (~2,12 MB → < 800 KB).
4. **Robustecer JS e acessibilidade de interação:** Envolver `notes-filter.js` e `note-share.js` em IIFEs com guardas `null`, aplicar *debounce* na live region de pesquisa, repor anúncio de cópia em `note-share.js` e subir `:focus-visible` em `site.css` para `2px`.
5. **Endurecer segurança e validação:**
   - Rever relatórios DMARC na Cloudflare e avançar `_dmarc` para `p=quarantine` (atualizando `OPERATIONS.md` e `check_production.py`).
   - Refinar `_headers` (CSP sem `'unsafe-inline'` fora de `/vitachart/app/*`, `COOP`/`CORP`, cache para `/assets/js/*` versionado) e adicionar `rel="noopener"` nos `<form target="_blank">`.
   - Expandir `scripts/check_site.py` (IDREFs ARIA, todos os CSS/`@font-face`, rotas `/pt/`, assets órfãos e filtro `.DS_Store` em `build_pages.py`).

### Fase C — Nice-to-Have / Dívida Técnica Menor
1. **Atualizar documentação e molde:** Sincronizar `README.md` (4 notas na Home, 53 HTML, commit/estado atual), `OPERATIONS.md` e `notes/_template.html` (`keywords`, `aria-current="location"`).
2. **Aplicar regra editorial de maiúsculas (`AGENTS.md`):** Rever as 10 páginas HTML + docs com meses/dias/estações em minúsculas e fechar o commit de `AGENTS.md`.
3. **Afinar metadados SERP e privacidade multilingue:** Encurtar as 5 meta descriptions > 165 caracteres; criar páginas dedicadas EN/ES/FR sob `/vitachart/privacy/` caso se pretenda indexabilidade e shell uniforme.
4. **Hardening de CI e automação de parciais:** Fixar `actions/checkout` e `actions/setup-python` por commit SHA completo; avaliar um gerador leve em Python stdlib para cabeçalho/rodapé/JSON-LD `#person` caso o número de páginas bilingues continue a crescer.
