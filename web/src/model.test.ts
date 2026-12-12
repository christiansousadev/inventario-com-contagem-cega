import { expect, it } from "vitest";
import { lerQuantidade } from "./model";
it("diferencia entrada vazia de estoque zero", () => {
  expect(lerQuantidade("")).toBeNull();
  expect(lerQuantidade("0")).toBe(0);
  expect(lerQuantidade("-3")).toBeNull();
  expect(lerQuantidade("18")).toBe(18);
});
