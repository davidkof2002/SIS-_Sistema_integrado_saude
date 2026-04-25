# SIS - Sistema Integrado de Saúde

O SIS é uma plataforma robusta desenvolvida para a gestão inteligente de serviços de saúde, conectando usuários e administradores. O sistema foca na integridade dos dados, segurança da informação e uma experiência de usuário (UX) fluida, com validações rigorosas tanto no front-end quanto no back-end.

---

# Stack Tecnológica
* Linguagem: Python (Versão - 3.14.3)
* Framework: Flask 3.1.3
* Engine de Template: Jinja2
---

# Visão Geral do Projeto

O sistema é dividido em módulos de acesso para Usuários e Administradores (ADM). Algumas páginas são estáticas, focadas em navegação e informação, enquanto as páginas críticas utilizam lógica de back-end para processamento de dados.

# Páginas Estáticas (Front-end)
* Tela de Boas-vindas: Interface de recepção inicial.
* Página "Sobre Nós: Informações institucionais e missão do SIS.
* Tela Inicial ADM (Navegação): Painel de acesso rápido para ferramentas administrativas.

---

# Regras de Negócio e Lógica de Back-end

As funcionalidades dinâmicas possuem travas de segurança para evitar erros de entrada e garantir a padronização do banco de dados.

# Sistema de Pré-cadastro e Login
A entrada de dados segue parâmetros rigorosos:

| Campo | Validação | Regras Aplicadas |
| Nome | Máximo 100 caracteres | Bloqueio de números e símbolos especiais (permitido apenas letras e acentos). |
| CPF | 11 dígitos numéricos | Validação de formato e conferência no banco de dados. |

* Ação de Cadastro: Persistência de dados segura após validação de duplicidade.
* Ação de Login: Verificação de credenciais em tempo real comparando inputs com os registros do banco.

# Módulo do Usuário
* Painel Pessoal: Fazer solicitação, suas solicitações e central de avisos.

# Módulo do Administrador (ADM)
* Gestão de Visitas: Solicitações de visitas e histórico completo de interações.
* Comunicação Direta: Envio de avisos e notificações importantes para a base de usuários.

---

# Tecnologias e Segurança
* Sanitização de Inputs: Tratamento de strings para evitar SQL Injection e Cross-Site Scripting (XSS).
* Tratamento de Exceções: Lógica de programação preparada para retornar erros amigáveis ao usuário caso as permissões ou limites de caracteres sejam violados.
* Integridade Referencial: Garantia de que todos os agendamentos estejam vinculados a perfis válidos.

---

# Design
O design do sistema foi planejado para acessibilidade e clareza visual.
[Acesse o Protótipo no Figma](https://www.figma.com/design/cJxlZAyuuC3W0pAIXAepzD/Sem-t%C3%ADtulo?node-id=0-1&t=mDwSSzLpqpOJot1K-0)
