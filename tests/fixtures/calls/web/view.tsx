import twice, { add as plus } from "./math";

export const Label = ({ n }: { n: number }) => <b>{plus(n, 1)}</b>;

export function View() {
  const [count, setCount] = useState(0);
  const bump = useCallback(() => setCount(twice(count)), [count]);
  return <div title={`n ${plus(1, 2)}`}>it's <Label n={count} /></div>;
}