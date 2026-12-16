# Retrogames Reinvented

[English](README.md) · **Português**

Recriações de jogos retrô clássicos, refeitas com gráficos modernos e jogáveis no navegador, no Windows ou como programa Python.

O objetivo do projeto é levar a sensação e a jogabilidade de jogos antigos de console e fliperama para versões novas, feitas do zero, com visual melhor. Todos os jogos deste repositório têm código e arte originais. Nenhuma ROM ou recurso protegido por direitos autorais está incluído.

## Jogos

| Jogo | Jogar no navegador | Jogar no Windows / Python | Documentação |
|------|--------------------|---------------------------|--------------|
| **EMBERHOLD** — dungeon crawler isométrico | [Jogar agora](games/emberhold/) | [Versão Python](games/emberhold/python/README.pt-BR.md) | [Notas de design](docs/EMBERHOLD.pt-BR.md) |
| **SLIPSTREAM** — jogo de corrida isométrico | [Jogar agora](games/slipstream/) | [Versão Python](games/slipstream/python/README.pt-BR.md) | [Notas de design](docs/SLIPSTREAM.pt-BR.md) |
| **SKY PATH** — jogo de tiro de voo estilo River Raid | [Jogar agora](games/skypath/) | [Versão Python](games/skypath/python/README.pt-BR.md) | [Notas de design](docs/SKYPATH.pt-BR.md) |
| **PITFALL REINVENTED** — corrida pela selva com cipós | [Jogar agora](games/pitfall/) | [Versão Python](games/pitfall/python/README.pt-BR.md) | [Notas de design](docs/PITFALL.pt-BR.md) |

Mais jogos serão adicionados com o tempo. Veja [Como adicionar um jogo](docs/ADDING_GAMES.pt-BR.md) para saber como o projeto é organizado.

## Jogar no navegador

Abra o link em qualquer navegador moderno, no computador, celular ou tablet. Não é preciso instalar nada.

- **Computador:** setas ou WASD para mover, Espaço ou J para golpear, Esc para voltar ao menu de heróis.
- **Celular ou tablet:** use o direcional na tela (canto inferior esquerdo) e o botão SWING (canto inferior direito). O modo paisagem funciona melhor.

Se você hospedar sua própria cópia, o GitHub Pages publica o site em `https://<seu-usuario>.github.io/Retrogames-Reinvented/`. Veja [Publicar no GitHub Pages](#publicar-no-github-pages).

## Jogar a versão Python

Requisito: Windows 10 ou superior. Não é preciso instalar mais nada antes.

1. Baixe o repositório (botão verde **Code**, depois **Download ZIP**) e descompacte.
2. Abra a pasta `games/emberhold/python`.
3. Clique com o botão direito em `run-emberhold.ps1` e escolha **Executar com o PowerShell**, ou execute isto no PowerShell, dentro dessa pasta:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-emberhold.ps1
   ```

Na primeira execução, o script cria um ambiente Python 3.12, instala o pygame e pergunta qual versão iniciar. As próximas execuções são mais rápidas.

Para gerar um único programa para Windows (`EMBERHOLD.exe`) que roda sem instalar nada, veja [games/emberhold/python/README.pt-BR.md](games/emberhold/python/README.pt-BR.md).

## Estrutura do repositório

```
index.html                  Página inicial com todos os jogos (página do GitHub Pages)
games/
  emberhold/
    index.html              EMBERHOLD para navegador (sem instalação, funciona offline)
    python/                 EMBERHOLD para Python / Windows
      emberhold_v1.py       Primeira versão
      emberhold_v2.py       Seleção de herói, personagens de desenho animado, paredes transparentes
      emberhold_v3.py       Corpos que giram, mais inimigos, corredores mais largos
      run-emberhold.ps1     Instalação e inicializador (permite escolher a versão)
      build-emberhold-exe.ps1  Gera um único EMBERHOLD.exe
      requirements.txt
      README.md / README.pt-BR.md
  slipstream/
    index.html              SLIPSTREAM para navegador
    python/                 SLIPSTREAM para Python / Windows
      slipstream.py         O jogo
      tracks_data.py        Traçados dos circuitos
      run-slipstream.ps1    Instalação e inicializador
      build-slipstream-exe.ps1  Gera um único SLIPSTREAM.exe
  skypath/
    index.html              SKY PATH para a web
    python/                 SKY PATH para Python / Windows
      skypath.py            O jogo
      run-skypath.ps1       Instalação e inicializador
      requirements.txt
      README.pt-BR.md
      requirements.txt
      README.md / README.pt-BR.md
  pitfall/
    index.html              PITFALL REINVENTED para a web
    python/                 PITFALL REINVENTED para Python / Windows
      pitfall.py            O jogo
      run-pitfall.ps1       Instalação e inicializador
      requirements.txt
      README.md / README.pt-BR.md
docs/
  EMBERHOLD.md / EMBERHOLD.pt-BR.md       Design do jogo e funcionamento do código
  SLIPSTREAM.md / SLIPSTREAM.pt-BR.md     Design e física do jogo de corrida
  SKYPATH.md / SKYPATH.pt-BR.md           Design do jogo de tiro de voo
  PITFALL.md / PITFALL.pt-BR.md           Design da corrida pela selva
  ADDING_GAMES.md / ADDING_GAMES.pt-BR.md Como adicionar um novo jogo
```

## Publicar no GitHub Pages

As versões para navegador são HTML simples, então o GitHub pode hospedá-las de graça:

1. No GitHub, abra o repositório e vá em **Settings → Pages**.
2. Em **Build and deployment**, defina **Source** como *Deploy from a branch*.
3. Escolha o branch `main` e a pasta `/ (root)`, depois clique em **Save**.
4. Depois de cerca de um minuto, o site fica disponível em `https://<seu-usuario>.github.io/Retrogames-Reinvented/`.

O GitHub Pages é gratuito para repositórios públicos. Mantenha o repositório público se quiser que outras pessoas joguem.

A página inicial escolhe o idioma automaticamente pelo idioma do navegador (português ou inglês). Os botões **English** e **Português** no rodapé trocam o idioma manualmente.

## Requisitos

- Versão para navegador: qualquer navegador moderno (Chrome, Edge, Firefox, Safari), no computador, celular ou tablet.
- Versão Python: Windows 10 ou superior. O inicializador instala o Python 3.12 e o pygame para você.

## Licença

Nenhuma licença foi escolhida ainda. Até que uma seja adicionada, todos os direitos são reservados ao autor.
