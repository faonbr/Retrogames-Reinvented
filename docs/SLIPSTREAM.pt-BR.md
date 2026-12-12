# SLIPSTREAM — notas de design e de código

[English](SLIPSTREAM.md) · **Português**

SLIPSTREAM é um jogo de corrida isométrico original. Você pilota um de dez carros em um circuito contra nove adversários. Os únicos controles são um volante e um acelerador. Soltar o acelerador freia o carro, então cada curva precisa ser feita na velocidade certa.

As equipes e os pilotos são fictícios. Os circuitos são traçados simplificados, inspirados em pistas reais, e não mapas exatos.

## Configuração da corrida

- **Carros:** 10. Cinco equipes com dois carros cada. Você pilota um carro da equipe escolhida, e seu companheiro de equipe é controlado pela IA.
- **Equipes:** Crimson Works (vermelha), Azure Racing (azul), Verdant GP (verde), Solaris Motorsport (amarela), Violet Dynamics (roxa).
- **Circuitos:** Interlagos (Brasil), Monza (Itália), Suzuka (Japão), Silverstone (Reino Unido).
- **Largura da pista:** as retas têm 15 m de largura, o suficiente para cinco carros lado a lado. As curvas fechadas estreitam para 12 m, o suficiente para quatro.
- **Voltas:** cada volta tem cerca de 1,4 a 2,1 km.
- **Carros:** cada carro tem 5 m de comprimento e 2 m de largura, desenhados na mesma escala da pista.
- **Duração:** 3, 5 ou 10 voltas.
- **Largada:** largada parada a partir do grid, depois de uma contagem com cinco luzes. O acelerador fica travado até as luzes apagarem.
- **Chegada:** quando você completa a última volta, os outros carros continuam correndo por até 30 segundos, e depois aparece a tabela de resultados.

## Controles

| Ação | Computador | Celular / tablet |
|------|------------|------------------|
| Esterçar para a esquerda / direita | Esquerda / direita ou A / D | Volante, canto inferior esquerdo: arraste para a esquerda ou direita |
| Acelerar | Seta para cima ou W | Pedal GAS, canto inferior direito |
| Frear | Soltar o acelerador | Tirar o pé do pedal GAS |
| Voltar ao menu | Esc | Toque no mini-mapa (versão para navegador) |

A direção responde gradualmente, como um volante de verdade. O acelerador também sobe e desce aos poucos: um toque leve dá força parcial e freio parcial, então você pode dosar o acelerador na curva. Soltar totalmente o acelerador aplica freio total.

## Física

O carro é um modelo de bicicleta com círculo de atrito.

- **Motor:** limitado pela potência, 620 kW, com aceleração máxima de 1,1 g.
- **Freios:** até 3,0 g quando o acelerador é solto.
- **Arrasto e resistência de rolamento:** o arrasto cresce com o quadrado da velocidade, então a velocidade máxima fica perto de 325 km/h.
- **Aderência:** os pneus fornecem uma força total fixa, 4,2 g no asfalto. Frear e curvar dividem esse limite. Frear forte consome aderência, então o carro não consegue virar tão rápido.
- **Curvas:** a velocidade máxima na curva depende do raio. Uma curva de 60 m de raio permite cerca de 180 km/h, e um grampo de 15 m cerca de 90 km/h.
- **Fora da pista:** o cascalho dá 2,6 g de aderência e a grama 1,8 g, com muito mais resistência ao rolamento.
- **Derrapagem:** quando o carro pede mais força de curva do que os pneus conseguem dar, a velocidade não acompanha o nariz e o carro escapa para fora.

## Pilotos da IA

Cada carro da IA olha adiante ao longo da linha central, com um controle de direção "pure pursuit", e usa um deslocamento lateral próprio para variar a trajetória. A velocidade-alvo vem dos mesmos limites de curva que o jogador enfrenta, com um fator de habilidade aleatório pequeno (de 95% a 100%). Assim, a IA freia antes das curvas da mesma forma que o jogador precisa.

## Colisões

Os carros se empurram quando se tocam, e o mais rápido perde um pouco de velocidade. As colisões são simples: não há dano nem penalidade.

## Como o código funciona

Python (`games/slipstream/python/slipstream.py`):

- **Pista:** os pontos de controle são suavizados com uma spline Catmull-Rom, depois suavizados de novo em cerca de 24 m e reamostrados a cada 2 metros. A velocidade alvo da IA também respeita o limite de esterçamento, então ela não tenta curvas mais fechadas do que as rodas permitem. O arquivo guarda a curvatura e um perfil de velocidade para a IA.
- **Corrida:** passo de física fixo a 120 Hz (dois subpassos por quadro a 60 FPS). A contagem de voltas usa a linha de chegada; a primeira passagem a partir do grid inicia a volta 1.
- **Desenho:** projeção isométrica com câmera que segue o jogador. A pista é desenhada como uma faixa de cascalho, zebras e asfalto. Os carros são desenhados nas cores da equipe, ordenados de trás para a frente.
- **Mini-mapa:** o circuito inteiro é desenhado uma vez, e os pontos dos carros são desenhados a cada quadro.

O navegador (`games/slipstream/index.html`) é uma adaptação direta, com as mesmas constantes e os mesmos dados de pista, usando canvas 2D. Ele roda em um relógio fixo de 60 Hz, então a velocidade da corrida não depende da taxa de atualização da tela.

## Ajustes

As constantes ficam no início de cada arquivo:

- Física: `POWER`, `ENG_MAX`, `BRAKE_MAX`, `KD`, `KGRIP`, `STEER_LOW`, `SURFACES`.
- Corrida: `LAP_CHOICES`, `TEAMS`, `AI_NAMES`.
- Circuitos: `tracks_data.py` (Python) ou `TRACK_DATA` no HTML. Os dois usam os mesmos pontos. Para adicionar uma pista, acrescente uma entrada e gere o HTML de novo a partir do modelo.

## Limitações conhecidas

- Os circuitos são estilizados. São reconhecíveis pelo formato, mas não são exatos no número e na sequência das curvas.
- Não há som, pit stops, desgaste de pneus nem danos.
- Por enquanto, só teclado. A versão para navegador também tem controles de toque.
- A IA é ajustada para corridas limpas e não faz estratégias de defesa nem de ataque.
