from dataclasses import dataclass


class Term:
    pass


@dataclass(frozen=True)
class App(Term):
    f: str
    args: tuple[Term, ...]


@dataclass(frozen=True)
class Var(Term):
    name: str


type Subst = dict[str, Term]


def subst(term: Term, subst: Subst) -> Term:
    match term:
        case Var(name):
            return subst.get(name, term)
        case App(f, args):
            return App(f, tuple(subst(arg, subst) for arg in args))


def pmatch(pattern: Term, term: Term) -> Subst:
    todo = [(pattern, term)]
    subst: Subst = {}
    while todo:
        p, t = todo.pop()
        match p:
            case Var(name):
                if name in subst:
                    if subst[name] != t:
                        return {}
                else:
                    subst[name] = t
            case App(f, args):
                if isinstance(t, App) and f == t.f and len(args) == len(t.args):
                    todo.extend(zip(args, t.args))
                else:
                    return {}
