# JUNGLE RUNNER — notas de design e de código

[English](PITFALL.md) · **Português**

JUNGLE RUNNER é uma corrida original pela selva em vista isométrica. O homem da selva corre da esquerda inferior para a direita superior ao longo de um caminho, e os perigos vêm na direção oposta. Você desvia, pula e balança em cipós para chegar ao objetivo de cada fase.

## Fases

Três fases, jogadas em ordem:

| Fase | Extensão | Perigos |
|------|----------|---------|
| 1: Borda da floresta | 900 m | Menos obstáculos |
| 2: Selva profunda | 1000 m | Mais obstáculos e animais |
| 3: Templo do rio | 1100 m | Mais obstáculos, animais e água |

Chegar ao fim de uma fase concede um bônus de 200 pontos mais a vida restante. Vencer a fase 3 vence o jogo.

## Controles

- **Esquerda / Direita:** deslocar-se pelo caminho (40 m/s). A selva tem cerca de 180 m de largura, e o caminho passa pelo meio, com 80 m de largura.
- **Espaço (no chão):** pular cerca de 1,6 vez a altura do corredor (cerca de 20 m), 4 s no ar. O corredor estica o corpo, levanta os braços e cresce enquanto sobe, como se estivesse mais perto de você.
- **Espaço (no ar, ao alcance de um cipó):** agarrar o cipó. O cipó precisa estar ao alcance horizontal e suas mãos perto da altura dele.
- **Espaço (no cipó):** soltar. Você mantém a velocidade do balanço e cai do cipó.
- **Navegador:** os botões na tela nos cantos inferiores (esquerda e direita à esquerda, PULAR à direita) aparecem em telas de toque.

O corredor fica no meio entre o canto inferior esquerdo e o centro da tela. A selva passa por ele.

## Perigos

| Perigo | Efeito |
|--------|--------|
| Pedra | Obstáculo baixo. Bater nele no chão: −25 de vida. |
| Árvore | Obstáculo alto. Bater nele no chão: −30 de vida. |
| Cobra | Criatura baixa. Bater nela no chão: −20 de vida. |
| Jaguar | Ativa quando você chega a 70 m, depois avança a 14 m/s. Contato: −35 de vida. |
| Pássaro | Voa por cima a 12 m/s. Bater nele no ar, na altura dele: −15 de vida. |
| Lago / rio | Cair na água custa uma vida. Pule por cima ou atravesse balançando. |

Pular um obstáculo funciona quando você está alto o bastante. Pedras, cobras e jaguares são baixos; árvores são altas; os pássaros voam na altura de um pulo.

## Cipós

- Os cipós ficam pendurados acima do caminho, perto de parte da água.
- Para agarrar um cipó, pressione Espaço no ar, perto dele e na altura certa.
- Enquanto você balança, o cipó balança com você. Pressione Espaço para soltar.
- Soltar **cedo demais**, antes de passar da água, faz você cair nela.
- Soltar **tarde**, no fim do balanço para a frente, leva você até o outro lado.

## Vida e vidas

- **Vida:** 100 pontos. Os golpes a reduzem. Vida zerada custa uma vida.
- **Invulnerabilidade:** depois de cada golpe você fica protegido por 1 segundo.
- **Vidas:** você começa com 3. Ao perder uma, volta ao último ponto de controle com vida cheia.
- **Pontos de controle:** um a cada 300 m da fase. O primeiro é o início. Um ponto de controle é passado quando você corre além dele.
- **Fim de jogo:** quando todas as vidas acabam.

## Pontuação

- Distância percorrida: poucos pontos enquanto você corre.
- Agarrar um cipó: +25.
- Fase concluída: 200 + vida restante.

## Notas de código

- O jogo é um único arquivo (`pitfall.py` em Python, `index.html` no navegador). Os dois usam as mesmas regras e constantes.
- O mundo é gerado com um gerador aleatório com semente, então cada fase tem o mesmo layout sempre.
- O balanço do cipó é um pêndulo simples: `omega += (−(g/L)·sen θ − amortecimento·omega)·dt`. Agarrar o cipó inicia o balanço com velocidade fixa.
- Os perigos comparam a caixa do jogador com a área e a faixa de altura de cada objeto.
