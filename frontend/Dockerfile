FROM node:24-alpine

WORKDIR /app

# Copia os manifestos primeiro para aproveitar o cache do Docker
COPY package.json package-lock.json* ./
RUN npm install

# Copia o restante do código gerado pelo Vite
COPY . .

# Expõe a porta padrão do Vite
EXPOSE 5173

# Inicia o servidor amarrado para aceitar conexões fora do container
CMD ["npm", "run", "dev", "--", "--host"]
