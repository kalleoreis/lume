# ✦ Lume

Aplicativo financeiro pessoal, local e sem senha. Você abre, informa o seu nome e cuida das suas contas, movimentações, cartões, faturas e caixinhas de reserva — tudo guardado no seu próprio computador, sem nuvem e sem cadastro em serviço nenhum.

## O que ele faz

- **Visão Geral** com patrimônio, receitas, despesas e resultado do mês.
- **Contas** correntes, digitais, carteiras e reservas, com saldo consolidado.
- **Movimentações** de receita, despesa e transferência, com categorias próprias.
- **Cartões de Crédito e Faturas**, com compras parceladas e pagamento de fatura.
- **Caixinhas** de qualquer instituição (Mercado Pago, Nubank, Inter...), vinculadas a uma conta ou avulsas, para dinheiro externo.
  - Aporte, retirada e transferência entre caixinhas.
  - Rendimento projetado a partir da remuneração contratada (ex.: 120% do CDI).
  - **CDI atualizado automaticamente** pela API pública do Banco Central do Brasil, sem chave de API.
  - Registro do rendimento real creditado, conforme o extrato da instituição.
- **Backups** locais do banco de dados, com restauração pela própria tela.
- Tema escuro azul meia-noite com dourado champanhe, menu lateral recolhível e modo claro.

## Como usar (Windows)

1. Instale o [Python](https://www.python.org/downloads/) marcando a opção de adicioná-lo ao PATH.
2. Baixe ou clone este repositório.
3. Execute `Instalar_App_Financeiro.bat` uma única vez — ele cria o ambiente e instala as dependências.
4. Para abrir o Lume no dia a dia, execute `Iniciar_App_Financeiro.bat`. O navegador abre em `http://127.0.0.1:5000`.
5. No primeiro acesso, o Lume pergunta o seu nome. Não há senha: é um aplicativo pessoal, feito para rodar só no seu computador.

Para parar, feche a janela preta do servidor.

## Seus dados ficam com você

- O banco de dados (`data/financeiro.db`) e os backups são criados **na sua máquina** e nunca são enviados ao GitHub — o `.gitignore` do projeto bloqueia esses arquivos.
- Se você usar o Lume em dois computadores, o código sincroniza pelo GitHub, mas os dados de cada máquina continuam separados. Para levar os dados de um computador ao outro, use o backup do próprio aplicativo.
- A chave interna que assina a sessão de login é gerada automaticamente na primeira abertura de cada instalação e fica guardada localmente, fora do repositório.

## Atenção

- O Lume foi feito para uso **local e pessoal**. Não exponha o aplicativo na internet sem antes adicionar autenticação com senha.
- A projeção de rendimento das caixinhas é uma estimativa com juros compostos e não representa promessa de rendimento. Impostos, IOF, carência e regras de cada instituição alteram o valor líquido recebido. Registre como rendimento real somente o valor efetivamente creditado.
- Faça backups regulares pela tela de Backups.

## Tecnologia

Python + Flask + SQLite, com HTML, CSS e JavaScript próprios. Fontes Manrope e Inter.

## Licença

MIT — veja o arquivo [LICENSE](LICENSE).
