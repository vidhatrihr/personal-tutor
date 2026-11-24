export interface User {
  id: number
  email: string
  username: string
}

export interface Token {
  access_token: string
  token_type: string
}

export interface LoginInput {
  email: string
  password: string
}

export interface RegisterInput {
  email: string
  username: string
  password: string
}
