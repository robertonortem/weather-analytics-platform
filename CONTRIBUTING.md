# 🤝 Guia de Contribuição - Weather Analytics Platform

Obrigado por considerar contribuir com o Weather Analytics Platform! Este documento fornece diretrizes para contribuições.

## 📋 Como Contribuir

### 1. **Fork e Clone**
```bash
# Fork o repositório no GitHub
# Clone seu fork
git clone https://github.com/seu-usuario/weather-analytics-platform.git
cd weather-analytics-platform
```

### 2. **Configurar Ambiente**
```bash
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 3. **Criar Branch**
```bash
git checkout -b feature/nova-funcionalidade
# ou
git checkout -b fix/correcao-bug
```

### 4. **Desenvolver**
- Faça suas alterações
- Teste o código
- Mantenha a documentação atualizada
- Siga as convenções de código existentes

### 5. **Commit e Push**
```bash
git add .
git commit -m "feat: adiciona nova funcionalidade X"
git push origin feature/nova-funcionalidade
```

### 6. **Pull Request**
- Abra um Pull Request no GitHub
- Descreva suas alterações
- Referencie issues relacionadas se aplicável

## 🎯 Tipos de Contribuições

### 🐛 **Correções de Bugs**
- Corrija bugs existentes
- Adicione testes para prevenir regressões
- Documente a correção

### ✨ **Novas Funcionalidades**
- Implemente novas funcionalidades
- Mantenha compatibilidade com versões anteriores
- Adicione documentação

### 📚 **Documentação**
- Melhore a documentação existente
- Adicione exemplos de uso
- Corrija erros de documentação

### 🧪 **Testes**
- Adicione testes unitários
- Melhore a cobertura de testes
- Adicione testes de integração

## 📝 Convenções de Código

### **Python**
- Siga PEP 8
- Use type hints
- Documente funções e classes
- Mantenha linhas com até 88 caracteres

### **Commits**
Use o padrão Conventional Commits:
```
feat: adiciona nova funcionalidade
fix: corrige bug na função X
docs: atualiza documentação
style: formatação de código
refactor: refatora código sem mudar funcionalidade
test: adiciona testes
chore: tarefas de manutenção
```

### **Estrutura de Arquivos**
```
weather-analytics-platform/
├── main.py                 # Código principal
├── requirements.txt        # Dependências
├── README.md              # Documentação principal
├── MANUAL_USO.md          # Manual de uso
├── SECURITY.md            # Documentação de segurança
├── CONTRIBUTING.md        # Este arquivo
├── LICENSE                # Licença MIT
├── .gitignore            # Arquivos ignorados
├── data/                 # Banco de dados
├── docs/                 # Documentação técnica
└── logs/                 # Logs do sistema
```

## 🧪 Testes

### **Executar Testes**
```bash
# Testar importação
python -c "import main; print('✅ Importação OK')"

# Testar funcionalidades básicas
python main.py
```

### **Verificar Código**
```bash
# Verificar sintaxe
python -m py_compile main.py

# Verificar imports
python -c "import main"
```

## 📋 Checklist para Pull Requests

- [ ] Código segue as convenções estabelecidas
- [ ] Documentação foi atualizada
- [ ] Testes foram adicionados/atualizados
- [ ] Código foi testado localmente
- [ ] Commit messages seguem o padrão
- [ ] Pull Request tem descrição clara

## 🐛 Reportar Bugs

### **Como Reportar**
1. Verifique se o bug já foi reportado
2. Use o template de issue
3. Inclua informações detalhadas:
   - Versão do Python
   - Sistema operacional
   - Passos para reproduzir
   - Comportamento esperado vs atual
   - Logs de erro (se houver)

### **Template de Bug Report**
```markdown
## 🐛 Descrição do Bug
Descrição clara do problema.

## 🔄 Passos para Reproduzir
1. Vá para '...'
2. Clique em '...'
3. Veja o erro

## ✅ Comportamento Esperado
O que deveria acontecer.

## ❌ Comportamento Atual
O que está acontecendo.

## 📋 Informações Adicionais
- Python: 3.11.x
- OS: Windows/Linux/Mac
- Versão: 1.0.0
```

## 💡 Sugestões de Melhorias

### **Áreas de Melhoria**
- Performance do sistema
- Interface de usuário
- Documentação
- Testes automatizados
- Novas funcionalidades
- Otimizações de código

### **Como Sugerir**
1. Abra uma issue com label "enhancement"
2. Descreva a melhoria proposta
3. Explique o benefício
4. Se possível, implemente e abra um PR

## 📞 Contato

- **Autor**: Roberto Carlos da Silva
- **Email**: [seu-email@exemplo.com]
- **GitHub**: [seu-github]
- **LinkedIn**: [seu-linkedin]

## 📄 Licença

Ao contribuir, você concorda que suas contribuições serão licenciadas sob a [Licença MIT](LICENSE).

---

**Obrigado por contribuir com o Weather Analytics Platform! 🚀**
