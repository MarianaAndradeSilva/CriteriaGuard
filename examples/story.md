# História de usuário

Como cliente da loja virtual, quero redefinir minha senha por e-mail,
para recuperar o acesso à minha conta quando eu a esquecer.

## Critérios de aceitação

- CA1: O sistema envia um e-mail com o link de redefinição para o endereço cadastrado.
- CA2: O link de redefinição expira em 30 minutos.
- CA3: A nova senha deve ter no mínimo 8 caracteres.
- CA4: Após 5 tentativas inválidas, o link é invalidado.
- CA5: O usuário recebe uma mensagem de confirmação após redefinir a senha.
