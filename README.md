# App Financeiro — versão 0.4

A versão 0.4 acrescenta o controle individual das Caixinhas do Mercado Pago.

## Atualização sem perder dados
1. Abra a versão 0.3 e faça um backup pelo aplicativo.
2. Extraia este ZIP em uma pasta nova.
3. Copie `data/financeiro.db` da versão 0.3 para `data/` desta versão, substituindo o banco vazio, se houver.
4. Execute `Instalar_App_Financeiro.bat` e depois `Iniciar_App_Financeiro.bat`.
5. Entre com o mesmo usuário e senha.

A nova versão cria as tabelas de Caixinhas ao iniciar e mantém contas, receitas, despesas, categorias, cartões, compras e faturas existentes.

## O que há de novo
- Caixinhas com nome próprio e conta principal vinculada.
- Saldo inicial individual.
- Aportes: diminuem o saldo disponível da conta principal e aumentam a Caixinha.
- Retiradas: diminuem a Caixinha e devolvem o valor à conta principal.
- Registro separado de rendimento real creditado.
- Saldo consolidado: conta principal + Caixinhas, sem contar duas vezes os aportes.
- Projeção de rendimento para 30 dias usando CDI anual informado manualmente e multiplicador de 120% do CDI.
- Dashboard passa a exibir o total nas Caixinhas.

## Atenção ao cadastrar
O saldo da conta principal do Mercado Pago deve representar somente o dinheiro disponível fora das Caixinhas. Informe o saldo de cada Caixinha separadamente. Assim, o patrimônio consolidado soma corretamente a carteira principal e as reservas, sem duplicação.

Se o saldo de abertura da conta Mercado Pago na versão anterior incluía o dinheiro já guardado nas Caixinhas, ajuste esse saldo antes de começar a lançar aportes/retiradas, para que ele represente apenas o saldo livre na conta principal.

## Sobre rendimentos
- O CDI é informado manualmente; esta versão não consulta a internet.
- A projeção de 120% do CDI é aproximada, com juros compostos, e não representa promessa de rendimento.
- Registre como rendimento real somente o valor efetivamente creditado, conforme extrato do Mercado Pago.
- Impostos, IOF, carência, datas de crédito e regras do produto podem alterar o valor líquido recebido.
- Não registre rendimento estimado como rendimento real.

## Testes e segurança
Os arquivos Python foram verificados quanto à sintaxe, mas esta versão ainda precisa de testes práticos no Windows. Confira os saldos com o extrato oficial e faça backups regulares. Não há integração automática com Mercado Pago.


## Ajustes da correção 0.4.1
- Separação entre CDI anual de referência (ex.: 10% a.a.) e remuneração contratada da Caixinha (ex.: 120% do CDI).
- O percentual de remuneração agora aceita valores acima de 100%, até 1.000%.
- A exclusão de Caixinha está disponível na listagem, com confirmação.
- Por segurança, só é possível excluir uma Caixinha com saldo atual zero e saldo inicial zero. Se houver saldo ou histórico que precise ser preservado, retire o dinheiro e/ou desative a Caixinha. A exclusão remove o histórico individual dela.
