# SKY PATH — notas de design e de código

[English](SKYPATH.md) · **Português**

SKY PATH é um jogo original de tiro de voo no estilo River Raid, em vista isométrica. Você pilota um jato por um caminho diagonal, do canto inferior esquerdo ao superior direito, troca de andar, reabastece nos depósitos no andar certo e luta até pousar.

## Aviões

Escolha um no começo:

| Avião | Casco | Combustível | Mísseis | Detectado a |
|-------|-------|-------------|---------|-------------|
| F-14 Tomcat | 120 | 100 | 6 | 300 m |
| F-16 Fighting Falcon | 100 | 90 | 4 | 320 m |
| F-22 Raptor | 130 | 110 | 8 | 220 m |

"Detectado a" é a distância que os inimigos precisam estar para começar a atirar. O F-22 é mais furtivo, então é mais difícil de ver.

## Controles

- **Cima / Baixo:** muda para o andar alto (42 m) ou baixo (12 m). A troca acontece a 22 m/s.
- **Esquerda / Direita:** desliza de lado pelo caminho (55 a 70 m/s, conforme o avião).
- **Tiro (canhão):** segure para atirar pelo caminho, no andar do avião. Os tiros acertam inimigos no mesmo andar.
- **Míssil:** míssil teleguiado que trava no inimigo mais próximo à frente. Munição limitada.
- **Navegador:** os botões na tela nos cantos inferiores (andar e deslize à esquerda, TIRO e MÍSSIL à direita) aparecem em telas de toque.

O avião fica no meio do caminho entre o canto inferior esquerdo e o centro da tela. O cenário passa por ele.

## Voo e velocidade

- O avião decola da pista inicial e acelera até 140 m/s (504 km/h).
- No ar a velocidade é fixa, com uma exceção: nos últimos 600 m de cada fase, o avião desacelera até 60 m/s. Essa é a aproximação para o pouso.

## Sobrevivência

- **Casco:** tiros inimigos, mísseis, bombas e colisões reduzem o casco. Casco zerado derruba o avião.
- **Combustível:** gasta 1 unidade por segundo no ar. Combustível zerado derruba o avião.
- **Mísseis:** munição limitada, mostrada no painel.
- **Vidas:** você começa com três aviões. Uma queda reinicia a fase atual. A pontuação continua.

## Reabastecimento

Os depósitos passam por você a cada 430 m, nas faixas alta ou baixa. Uma linha ciano (alto) ou laranja (baixo) mostra o andar em que cada depósito reabastece.

- Passe sobre um depósito no andar certo para reabastecer a 40 unidades por segundo enquanto passa.
- No andar errado o depósito não faz nada, e o avião não sofre dano.
- Depósitos não causam dano ao voar sobre eles. Tiros disparados no andar baixo (canhão, ou um míssil voando baixo) podem destruir um depósito, e um depósito destruído não reabastece o avião. Tiros no andar alto passam por cima dos depósitos.

## Construções no solo

Nas fases do deserto e da floresta, há construções no caminho cerca de a cada 260 m, em faixas aleatórias pelo caminho. Elas têm 20 m de altura. Um avião no andar baixo que bater em uma delas cai. Um avião no andar alto passa por cima. As construções não podem ser destruídas.

## Inimigos

| Inimigo | Comportamento |
|---------|---------------|
| Caça MiG | Voa na sua direção a 80 m/s, zigue-zagueia pelo caminho e dispara rajadas de canhão. Um acerto o destrói. |
| Bombardeiro | Lento, precisa de três acertos. Lança bombas que caem no chão. As bombas só atingem aviões no andar baixo. |
| Míssil teleguiado | Persegue você a 230 m/s por até 9 segundos. Pode ser abatido. |

Os inimigos sempre surgem à frente do avião e vêm na sua direção. A frequência aumenta nas fases mais difíceis, e a fase do mar tem a maior frequência.

## Fases

1. **Deserto:** pista de decolagem e de pouso, areia, cactos.
2. **Floresta:** árvores em todas as partes, uma pista mais longa.
3. **Porta-aviões:** o mar, com o porta-aviões como pista de pouso. A tolerância de pouso é menor aqui.

Cada fase começa com o avião no chão e termina com um pouso.

## Pouso

Um pouso só conta se todas estas condições forem verdadeiras quando o avião chegar à pista:

- O avião está no andar baixo e nivelado (não subindo nem descendo).
- O avião está devagar o bastante (80 m/s ou menos). Ele desacelera sozinho nos últimos 600 m, então você pousa calculando o momento da aproximação.
- O avião está a até 8 m do centro da pista (6 m no porta-aviões).

Se o avião chegar ao fim da pista sem pousar, ele cai.

## Pontuação

- MiG: 150. Bombardeiro: 400. Míssil teleguiado: 100. Depósito: 50.
- Bônus de pouso: 500 + 2 × casco + 3 × combustível restante.

## Notas de código

- A versão Python (`games/skypath/python/skypath.py`) usa pygame.
- A versão para navegador (`games/skypath/index.html`) é um jogo em canvas de um único arquivo, com as mesmas regras.
- A física roda em duas subetapas por quadro, a 120 passos por segundo.
- A projeção isométrica leva um deslocamento no caminho (du ao longo do caminho, dv transversal) e a altura z para a tela com `sx = VX + (du + dv) · CK` e `sy = VY + (dv − du) · CK − z · K`. `CK = 0,6325 · 3,2`.
- As constantes de ajuste ficam no início de cada arquivo (`CRUISE`, `ALT_RATE`, `LAND_LEN`, `REFUEL_RATE`, a tabela `AIRCRAFT` e a tabela `LEVELS`).
