export function add(a: number, b: number): number {
  return a + b;
}

export default function twice(a: number): number {
  return add(a, a);
}