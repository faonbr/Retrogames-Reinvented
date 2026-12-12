# EMBERHOLD — notas de design e de código

[English](EMBERHOLD.md) · **Português**

EMBERHOLD é um dungeon crawler isométrico original. Você escolhe um herói, desce por uma série de andares gerados proceduralmente, enfrenta monstros e procura a escada brilhante que leva ao próximo andar. Sua luz vem de uma lanterna, e as paredes ao redor escondem o que está atrás delas.

Ele é inspirado no gênero de aventuras de masmorra dos jogos de ação de console dos anos 1990. Não compartilha código, arte, nomes ou fases com nenhum jogo comercial.

## Versões

| Arquivo | O que acrescenta |
|---------|------------------|
| `emberhold_v1.py` | Primeira versão isométrica. Um personagem, slimes e esqueletos básicos. |
| `emberhold_v2.py` | Seleção de herói (quatro classes), personagens de desenho animado com animação de parado, andando e atacando, e paredes que ficam transparentes quando escondem um personagem. |
| `emberhold_v3.py` | Os personagens viram para o lado em que andam. Novos inimigos (goblin, múmia, orc), corredores com duas casas de largura e paredes com meia casa de espessura. |
| `games/emberhold/index.html` | Versão para navegador do v3, em um único arquivo, sem bibliotecas. Mesmos heróis, inimigos, fases e iluminação. Controles de toque para celulares e tablets. |

A versão para navegador é uma reescrita em JavaScript do v3. As duas deveriam se comportar do mesmo jeito, mas a versão do navegador é uma cópia separada: uma mudança em uma não altera a outra.

## Heróis

Cada herói tem um equilíbrio diferente de vida, velocidade, dano e alcance. Os valores ficam numa tabela no início do código de cada versão.

| Herói | Vida | Velocidade | Força | Alcance | Arma |
|-------|------|------------|-------|---------|------|
| Bárbaro | 10 | Lenta | Alta | Médio | Machado |
| Mago | 6 | Média | Baixa | Longo | Cajado com faíscas azuis |
| Anão | 10 | Lenta | Alta | Curto | Martelo |
| Elfo | 7 | Rápida | Baixa | Médio | Adaga, ataques rápidos |

## Inimigos

| Inimigo | Aparece | Vida | Observações |
|---------|---------|------|-------------|
| Slime | Em todos os andares | 3 | Lento, quica ao se mover |
| Goblin | Do andar 2 em diante | 3 | Rápido, carrega uma faca pequena |
| Esqueleto | Do andar 3 em diante | 5 | Ossos que chacoalham |
| Múmia | Do andar 3 em diante | 6 | Lenta, enfaixada, olhos brilhantes |
| Orc | Do andar 4 em diante | 9 | Clava pesada, bate forte |
| Espectro | Do andar 4 em diante | 8 | Flutua, bate forte |

Andares mais profundos têm mais inimigos, e eles são mais resistentes.

## Controles

| Ação | Computador | Celular / tablet |
|------|------------|------------------|
| Mover | Setas ou WASD | Direcional na tela (canto inferior esquerdo) |
| Atacar | Espaço ou J | Botão SWING (canto inferior direito) |
| Voltar ao menu de heróis | Esc | MENU (canto superior direito) |
| Escolher herói | Esquerda / direita ou A / D | Toque no herói, toque de novo para começar |
| Começar | Enter ou Espaço | Toque de novo no herói escolhido |
| Tentar de novo após morrer | R | Toque em qualquer lugar |

## Fases

Cada andar é gerado aleatoriamente:

1. Salas de tamanhos aleatórios são colocadas sem se sobrepor.
2. Cada sala é ligada à anterior por um corredor. Os corredores têm duas casas de largura.
3. A última sala tem a escada. A primeira sala é onde você começa.
4. Algumas paredes das salas recebem uma tocha.
5. Os inimigos são colocados em todas as salas, exceto na primeira.

## Como o código funciona (versão Python)

- **Desenho:** pygame. O mundo é desenhado em coordenadas isométricas, convertido para coordenadas de tela com `iso(x, y)` e ordenado do fundo para a frente pela profundidade (`x + y`).
- **Paredes:** cada casa de parede vira lâminas finas nos lados que dão para o chão aberto. As mesmas lâminas servem para desenhar e para colisão, então o que você vê é o que bloqueia você.
- **Iluminação:** a cena é desenhada inteira e depois multiplicada por um mapa de luz. O mapa de luz é uma cor escura de ambiente somada a sprites de brilho (lanterna, tochas, escada).
- **Paredes transparentes:** uma parede que está na frente de um personagem e perto da lanterna é desenhada com opacidade reduzida.
- **Animação dos personagens:** um esqueleto procedural. Os membros são linhas com contorno. Respiração parada, ciclo de caminhada e golpe são controlados pelo tempo e pelo estado. Os corpos viram suavemente na direção do movimento.

## Como o código funciona (versão para navegador)

A versão para navegador é um único arquivo HTML, sem dependências:

- **Desenho:** canvas HTML, contexto 2D. A iluminação usa os modos de composição `lighter` e `multiply`.
- **Laço principal:** `requestAnimationFrame`, com o passo de tempo limitado para que um quadro lento não teletransporte o jogador.
- **Entrada:** eventos de teclado, mais eventos de ponteiro para os controles na tela. As zonas de toque são definidas perto do código de entrada, no fim do arquivo.
- **Estrutura:** classes `Level`, `Player`, `Enemy`, `Particle` e `Game`, com funções de desenho para personagens e inimigos.

## Ajustes

Os valores comuns são constantes no início de cada arquivo:

- Python: `WALL_T` (espessura da parede), `CORRIDOR_W` (largura do corredor), `TURN_SPEED`, `CLASSES`, `ENEMY_TYPES`.
- Navegador: as constantes equivalentes no início do bloco `<script>`, além de `CLASSES` e `ENEMY_TYPES`.

## Limitações conhecidas

- A versão para navegador foi testada principalmente no computador. O layout e a taxa de quadros no celular dependem do aparelho.
- O build `.exe` para Windows não foi testado em todas as configurações do Windows.
- Ainda não há som.
