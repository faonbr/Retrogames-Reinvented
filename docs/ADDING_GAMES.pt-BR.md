# Como adicionar um jogo

[English](ADDING_GAMES.md) · **Português**

Cada jogo fica na própria pasta dentro de `games/`, com a versão para navegador no topo e as versões para desktop em uma subpasta.

```
games/
  seu-jogo/
    index.html          A versão para navegador: um único arquivo, sem precisar de internet
    python/             Opcional: versão para desktop ou Python
      seu_jogo.py
      requirements.txt
      run-seu-jogo.ps1
      README.md
```

## Passos

1. **Crie a pasta** `games/seu-jogo/`, usando palavras minúsculas separadas por hífen.
2. **Faça a versão para navegador** como um único `index.html`. Mantenha scripts e estilos embutidos, para que o arquivo funcione offline e no GitHub Pages.
3. **Adicione a versão para desktop** (opcional) em `games/seu-jogo/python/`. Copie o inicializador e os scripts de build do EMBERHOLD e troque apenas os nomes dos arquivos. Mantenha o inicializador relativo à própria pasta, para que funcione de qualquer lugar.
4. **Adicione um README** para a pasta do jogo, com controles e passos de execução. Se quiser, crie também um `README.pt-BR.md`.
5. **Adicione uma nota de design** em `docs/`, com o nome do jogo (por exemplo `docs/SEU-JOGO.md`).
6. **Adicione um card** no `index.html` da raiz. Copie um bloco `<a class="card">` existente e troque título, descrição e link. Também é preciso acrescentar os textos em português e em inglês no objeto `TEXT` do script, se o card tiver texto traduzido. Remova o card "Em breve" quando um jogo real ocupar o lugar.
7. **Adicione uma linha** na tabela de Jogos do `README.md` da raiz (e do `README.pt-BR.md`).

## Regras

- Apenas código e arte originais. Não adicione ROMs, sprites protegidos por direitos autorais, músicas ou nomes de jogos comerciais.
- Cada versão para navegador deve funcionar sem nenhuma etapa de build.
- Mantenha a versão para navegador e a versão para desktop sincronizadas quando mudar regras compartilhadas, ou registre a diferença no README do jogo.
