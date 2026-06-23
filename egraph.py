# Based on https://github.com/mwillsey/microegg
from dataclasses import dataclass, field
from term import Term, Var, App

type Id = int


@dataclass(frozen=True)
class Node:
    f: str
    args: tuple[Id, ...]


type Subst = dict[str, Id]


@dataclass
class EGraph:
    memo: dict[Node, Id] = field(default_factory=dict)
    uf: list[Id] = field(default_factory=list)

    def add_node(self, node: Node) -> Id:
        id = self.memo.get(node)
        if id is not None:
            return self.find(id)
        else:
            id = len(self.uf)
            self.uf.append(id)
            self.memo[node] = id
            return id

    def app(self, f: str, *args: Id) -> Id:
        assert all(isinstance(arg, int) for arg in args)
        return self.add_node(Node(f, args))

    def find(self, id: Id) -> Id:
        while self.uf[id] != id:
            id = self.uf[id]
        return id

    def union(self, id1: Id, id2: Id):
        a, b = self.find(id1), self.find(id2)
        if a != b:
            self.uf[a] = b

    def nodes_in_class(self, id: Id) -> list[object]:
        id = self.find(id)
        return [obj for obj, obj_id in self.memo.items() if self.find(obj_id) == id]

    def is_eq(self, a: Id, b: Id) -> bool:
        return self.find(a) == self.find(b)

    def canonize_node(self, node: Node) -> Node:
        return Node(f=node.f, args=tuple(self.find(arg) for arg in node.args))

    def rebuild(self):
        copy_memo = self.memo.copy()
        while True:
            done = True
            for node, id in copy_memo.items():
                id = self.find(id)
                new_node = self.canonize_node(node)
                new_id = self.add_node(new_node)
                if new_id != id:
                    self.union(id, new_id)
                    done = False
            if done:
                return

    def ematch(self, pattern: Term, id: Id) -> list[Subst]:
        return self.ematch_rec(pattern, id, {})

    def ematch_rec(self, pattern: Term, id: Id, subst: Subst) -> list[Subst]:
        id = self.find(id)
        match pattern:
            case Var(name):
                if name in subst:
                    if self.is_eq(subst[name], id):
                        return [subst]
                    else:
                        return []
                else:
                    return [{**subst, name: id}]
            case App(f, args):
                results = []
                for node in self.nodes_in_class(id):
                    if node.f == f and len(node.args) == len(args):
                        todo = [subst]
                        for arg_pattern, arg_id in zip(args, node.args):
                            todo = [
                                subst1
                                for subst0 in todo
                                for subst1 in self.ematch_rec(
                                    arg_pattern, arg_id, subst0
                                )
                            ]
                        results.extend(todo)
                return results
            case _:
                raise ValueError(f"Unexpected pattern: {pattern}")


def test_egraph():
    E = EGraph()
    a = E.app("a")
    b = E.app("b")
    fa = E.app("f", a)
    fb = E.app("f", b)
    E.union(a, b)
    assert E.is_eq(a, b)
    assert not E.is_eq(fa, fb)
    E.rebuild()
    assert E.is_eq(a, b)
    assert E.is_eq(fa, fb)

    assert len(E.ematch(App("f", (Var("x"),)), E.find(fa))) == 2


if __name__ == "__main__":
    test_egraph()
