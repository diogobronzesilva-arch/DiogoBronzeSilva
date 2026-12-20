# Diogo Silva — diogobronzesilva.com

Website pessoal e publicação editorial bilingue (EN / PT-PT) de Diogo Bronze Silva. As páginas editoriais usam HTML e CSS estáticos, com JavaScript local para filtros, partilha e controlos da demonstração do VitaChart. A demonstração interativa em `/vitachart/app/` inclui o seu próprio pacote JavaScript. Um script Python valida e prepara a publicação em Cloudflare Pages.

Domínio: **diogobronzesilva.com**  
Email público: **hello@diogobronzesilva.com**

## Estado atual — 20 de Dezembro de 2026

O site está publicado no Cloudflare Pages (commit de referência em `main`: `6a39764`, PR #105), com DNS e DNSSEC no Cloudflare. O domínio continua registado na Hostinger, com renovação automática ativa. A entrada de email encaminha pelo Cloudflare e a saída usa Resend via Gmail. O estado de produção e o DMARC em `p=none`, com relatórios a recolher no Cloudflare, estão registados em [OPERATIONS.md](OPERATIONS.md).

Na branch `chore/audit-fixes-abc` foram aplicadas as melhorias das Fases A, B e C de [AUDIT.md](AUDIT.md) (limpeza de `vitachart/screenshots/` e legado morto, cache-busting obrigatório em CSS/JS, acessibilidade WCAG AA e ARIA, desacoplamento de fontes, otimização de imagens, endurecimento de `_headers`/JS/CI e atualização documental). Estas alterações aguardam revisão e merge expresso para `main`.

## Estrutura

```text
index.html / pt/index.html                            → / e /pt/
work/index.html / work/pt/index.html                  → /work/ e /work/pt/
projects/index.html / projects/pt/index.html          → /projects/ e /projects/pt/
projects/vitachart/{,pt/,es/,fr/}index.html           → /projects/vitachart/ (4 idiomas)
projects/bronze-art-galleries/{,pt/}index.html        → /projects/bronze-art-galleries/
projects/bronze-clinical/{,pt/}index.html             → /projects/bronze-clinical/
projects/cutline/{,pt/}index.html                     → /projects/cutline/
vitachart/{,pt/,es/,fr/}index.html                    → /vitachart/ (demonstração interativa 1.3.2)
vitachart/apoio/{,en/,es/,fr/}index.html              → /vitachart/apoio/ (guia e apoio em 4 idiomas)
vitachart/privacy/index.html                          → /vitachart/privacy/
vitachart/app/                                        → demonstração interativa e respetivos ativos
notes/index.html / notes/pt/index.html                → /notes/ e /notes/pt/
notes/<slug>/index.html                               → /notes/<slug>/ (ensaios)
notes/_template.html                                  → molde local excluído da publicação
contact/index.html / contact/pt/index.html            → /contact/ e /contact/pt/
404.html                                              → página de erro (noindex)
feed.xml, sitemap.xml, robots.txt, llms.txt, llms-full.txt, _headers
assets/css/site.css                                   → folha de estilos principal unificada
assets/js/notes-filter.js                             → filtros progressivos e pesquisa em /notes/
assets/js/note-share.js                               → botão discreto «Copiar ligação» nos ensaios
assets/js/vitachart-demo.js                           → demonstração interativa local do VitaChart
assets/fonts/                                         → tipografia self-hosted (.woff2)
assets/img/                                           → fotografia, Open Graph e vinhetas
brand/                                                → wordmark e monograma vetoriais SVG
scripts/check_site.py, build_pages.py, check_pages_output.py, check_production.py, test_site_seo.py
.github/workflows/site-checks.yml                     → CI para PRs e main
.github/workflows/production-audit.yml                → auditoria semanal de produção e DNS
```

A raiz deste repositório é a fonte de verdade do site. Não deve existir uma pasta intermédia com uma cópia datada do website.

## Arquitectura editorial

A navegação principal é:

**Home · Work · Projects · Notes · Contact** *(em português: **Início · Trabalho · Projetos · Notas · Contacto**)*, acompanhada à direita por um seletor tipográfico minimalista **`EN / PT`** (sem caixas nem pílulas junto ao wordmark).

- **Home (`/` e `/pt/`):** capa editorial executiva centrada nos textos — abertura com retrato e tese pessoal/profissional, seguida imediatamente por *Latest Notes* / *Notas recentes*, resumo unificado de *Trabalho & Iniciativas*, secção pessoal *At Home* / *Em casa* e subscrição editorial (Buttondown).
- **Work (`/work/` e `/work/pt/`):** faixa de factos de carreira + pensamento estruturado sobre vendas B2B SaaS, *Deal Intelligence*, decisão e relações humanas.
- **Projects (`/projects/` e `/projects/pt/`):** AI Sales Systems, Bronze Art & Galleries (`bronzeart.pt`), Bronze Clinical, VitaChart (com suporte separado Creighton e Billings na 1.3.2) e Cutline.
- **Notes (`/notes/` e `/notes/pt/`):** biblioteca de ensaios com bloco curado *Start here* / *Por onde começar*, filtros progressivos por tema/idioma e pesquisa rápida, além de *Podcasts and Live Interviews*. Cada artigo inclui leituras relacionadas por tema e ação «Copiar ligação».
- **Contact (`/contact/` e `/contact/pt/`):** email, Newsletter, LinkedIn e Bronze Art.

O site não deve transformar-se num CV online, landing page comercial ou exercício de personal branding.

## Princípios de Work

A página Work organiza-se em torno de três ideias:

1. **Sales is conversation.**
2. **Good salespeople help people decide. They don't decide for them.**
3. **AI should remove the work around the conversation, not the conversation itself.**

A experiência profissional serve para sustentar estas ideias, não para transformar a página numa cronologia de cargos. Para a cronologia completa, o site aponta para LinkedIn.

## Publicar uma nota nova

1. Criar `notes/<slug>/index.html` a partir de `notes/_template.html`.
2. Actualizar título, descrição, canonical, Open Graph, JSON-LD, data, língua e conteúdo.
3. Adicionar a entrada no topo da secção de notas recentes em `notes/index.html`.
4. Adicionar a URL a `sitemap.xml`.
5. Adicionar um `<item>` no topo de `feed.xml`.
6. Actualizar sempre `Latest Notes` na Home, mantendo apenas as quatro notas publicadas mais recentes, por ordem decrescente de data (validado por `scripts/check_site.py`).

O RSS contém apenas textos publicados. Participações em podcasts ou entrevistas não entram no feed.

## Podcasts and Live Interviews

Participações seleccionadas em podcasts e entrevistas ao vivo sobre filosofia, teologia, cultura, vendas ou outros temas editoriais pertencem a **Notes**, numa secção `Podcasts and Live Interviews`, acima de `Earlier Notes`.

Não criar uma página de podcasts separada enquanto existirem apenas algumas participações. Evitar embeds, usar links externos simples para manter o site leve e sem JavaScript.

## Newsletter

Os formulários apontam para Buttondown:

`https://buttondown.com/api/emails/embed-subscribe/bronze_da_silva`

O formulário aparece no índice de Notes e no fim de cada artigo. Usa validação HTML nativa e abre a confirmação num novo separador.

## SEO e partilha

Manter em cada página publicada:

- `<title>` e meta description
- canonical
- Open Graph e Twitter card
- JSON-LD apropriado
- imagem OG 1200×630 quando disponível

`sitemap.xml`, `robots.txt`, RSS e `llms.txt` devem ser actualizados quando a arquitectura ou o conteúdo publicado muda.

## Design

- Papel: `#FBFAF7`
- Tinta: `#191814`
- Bronze: `#8A6A3C`
- Serif: Newsreader
- Sans: Instrument Sans

A estética deve continuar editorial, calma, clássica e com muito espaço negativo. Evitar elementos visuais típicos de SaaS, animações gratuitas, cartões excessivos e componentes que façam o site parecer um template.

### Revisão editorial e estabilidade de navegação — 21 de Novembro de 2026

- **Seletor de idioma tipográfico (`EN / PT`):** em computador fica à direita da navegação, com um divisor de `1px`. Em ecrãs estreitos fica na linha da assinatura, acima da navegação, com alvos de pelo menos `44 × 44px`.
- **Estabilidade entre páginas:** `scrollbar-gutter: stable` em `html`, indicador ativo `[aria-current]` fora do fluxo e `line-height: 1.4` nas ligações do cabeçalho.
- **Medição local em Chrome:** os links do cabeçalho conservaram a posição horizontal em `/work/`, `/notes/` e `/contact/` a `1440 × 900px` e em `/work/pt/` e `/notes/pt/` a `390 × 844px`.
- **Home centrada nos textos e biblioteca `/notes/` funcional:** `Latest Notes` sobe para 2.º bloco da Home; `/notes/` ganha bloco «Por onde começar», filtros progressivos por tema/idioma e pesquisa; artigos ganham leituras relacionadas e botão «Copiar ligação».
- **Folhas de estilo e scripts versionados:** `site.css?v=20261220-1` é usada pelos 53 HTML do site fora de `/vitachart/app/`, contando com `404.html` e o molde local de notas. Todos os ficheiros em `/assets/css/` e `/assets/js/` usam `?v=` obrigatório e validado.

## Privacidade e dependências

As páginas editoriais são legíveis sem JavaScript e o seu código não inclui ferramentas de analytics. O validador `scripts/check_site.py` verifica os três scripts diferidos das páginas que os usam (`vitachart-demo.js`, `notes-filter.js` e `note-share.js`). A demonstração interativa carrega o pacote próprio em `/vitachart/app/` e tem uma ligação para abrir em ecrã inteiro.

As fontes (Newsreader e Instrument Sans) são self-hosted localmente em `/assets/fonts/` através de ficheiros `.woff2` e regras `@font-face` em `site.css`, eliminando pedidos externos a CDNs de terceiros.

Buttondown só recebe dados de quem opta por subscrever a newsletter.

## Engenharia e publicação

A raiz deste repositório é a fonte de verdade do site. O Cloudflare Pages publica os ficheiros preparados em `dist/`; não edites manualmente essa pasta.

O fluxo normal é:

`branch → pull request → Site checks → squash merge para main → deploy automático no Cloudflare Pages`

A branch `main` está protegida. O check obrigatório `Site checks` valida o conteúdo, executa o empacotador usado na publicação e confirma que `dist/` contém apenas ficheiros públicos antes do merge.

O workflow `Production audit` corre semanalmente e pode também ser iniciado manualmente. Compara o website publicado com `main` e verifica rotas, cabeçalhos, feed, sitemap, redirecionamento canónico, links de email sem JavaScript e os registos DNS públicos usados pelo Cloudflare Email Routing, Resend e DMARC.

### Cloudflare Pages

O projeto Pages `diogobronzesilva` está ligado ao GitHub e usa:

- Production branch: `main`.
- Framework preset: None.
- Build command: `python3 scripts/build_pages.py`.
- Build output directory: `dist`.
- Domínios públicos: `diogobronzesilva.com` e `www.diogobronzesilva.com`.

O domínio principal é o canónico. Uma Redirect Rule da zona redireciona `www` para o domínio principal, preservando caminho e query string; `_redirects` não implementa redirecionamentos entre domínios. O ficheiro `_headers` aplica os cabeçalhos de segurança e revalidação. O antigo ficheiro Apache `.htaccess` foi removido: o artefacto Cloudflare Pages nunca o publicava e as funções necessárias já estão cobertas pela página `404.html`, pela regra de redirecionamento da zona e por `_headers`.

Para uma verificação manual da publicação já concluída, corre `python3 scripts/check_production.py` a partir de `main` depois do deploy. O script compara o site público com o código local; não o executes antes de uma alteração ainda não publicada.

### Email do domínio

O email de entrada usa Cloudflare Email Routing, com catch-all e regras explícitas para `diogo@` e `hello@`, encaminhadas para a caixa pessoal Gmail. O catch-all cobre aliases futuros; Email Routing não fornece uma caixa postal.

O domínio está verificado no Resend para envio. O Gmail está configurado para enviar como `diogo@diogobronzesilva.com` através do SMTP do Resend. Isto não transforma o Resend numa caixa postal. O encaminhamento de entrada e o envio de saída foram testados. Em 28 de Setembro de 2026, uma mensagem enviada como `diogo@diogobronzesilva.com` chegou à caixa pessoal Gmail e o remetente foi confirmado.

Os links `mailto:` em Work e Contact estão envolvidos em comentários `email_off`. Esta exceção evita que a ofuscação de endereços da Cloudflare substitua os links e injete `email-decode.min.js`; a ofuscação global da Cloudflare mantém-se ativa para quaisquer outros endereços.

Não guardes endereços de destino privados, credenciais SMTP nem chaves API neste repositório. O estado detalhado, as dependências e os pontos ainda por rever estão em [OPERATIONS.md](OPERATIONS.md).

### Demonstração enviada aos testers

`/vitachart/?demo=1` mantém o endereço usado nos convites. A página incorpora a demonstração interativa 1.3.2, com registos fictícios, seleção de método e opção de abrir em ecrã inteiro. Também liga aos relatórios de exemplo de 28 e 47 dias. A versão e a origem do pacote constam de `vitachart/app/release-info.json`. Os códigos privados de acesso ficam apenas no email.
