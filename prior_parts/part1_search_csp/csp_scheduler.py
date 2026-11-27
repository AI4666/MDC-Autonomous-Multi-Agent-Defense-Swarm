def mrv_variable(domains):
    """
    Minimum Remaining Values (MRV) heuristic:
    Selects the unassigned variable with the fewest remaining valid domain values.
    """
    if not domains:
        return None
    return min(domains, key=lambda v: len(domains[v]))

def consistent(var, val, assignment, constraints):
    """
    Checks if assigning var = val is consistent with current assignment
    given the binary constraints.
    """
    for (x, y), check in constraints:
        if var == x and y in assignment:
            if not check(val, assignment[y]):
                return False
        if var == y and x in assignment:
            if not check(assignment[x], val):
                return False
    return True

def backtrack(assignment, domains, constraints, stats=None):
    """
    Standard Backtracking search with MRV variable selection.
    """
    if stats is None:
        stats = {"assignments": 0, "backtracks": 0}

    if len(assignment) == len(domains):
        return assignment

    unassigned = {v: domains[v] for v in domains if v not in assignment}
    var = mrv_variable(unassigned)

    for val in domains[var]:
        if consistent(var, val, assignment, constraints):
            assignment[var] = val
            stats["assignments"] += 1
            result = backtrack(assignment, domains, constraints, stats)
            if result is not None:
                return result
            assignment.pop(var)
            stats["backtracks"] += 1

    return None

def forward_check(var, val, domains, assignment, constraints):
    """
    Forward checking inference:
    Prunes incompatible values from domains of all unassigned neighbors.
    Returns:
        pruned_domains: updated copy of domains if all remaining domains non-empty,
        None if any domain becomes empty (wipeout).
    """
    new_domains = {v: list(vals) for v, vals in domains.items()}
    new_domains[var] = [val]

    for (x, y), check in constraints:
        other = None
        current_val = val
        if x == var and y not in assignment:
            other = y
            condition = lambda o_val: check(current_val, o_val)
        elif y == var and x not in assignment:
            other = x
            condition = lambda o_val: check(o_val, current_val)

        if other is not None:
            filtered = [ov for ov in new_domains[other] if condition(ov)]
            if not filtered:
                return None  # Domain wipeout detected
            new_domains[other] = filtered

    return new_domains

def backtrack_fc(assignment, domains, constraints, stats=None):
    """
    Backtracking search with Minimum Remaining Values (MRV) and Forward Checking (FC).
    Early-prunes domains after every assignment, detecting failures before exploring dead ends.
    """
    if stats is None:
        stats = {"assignments": 0, "backtracks": 0}

    if len(assignment) == len(domains):
        return assignment

    unassigned = {v: domains[v] for v in domains if v not in assignment}
    var = mrv_variable(unassigned)

    for val in domains[var]:
        if consistent(var, val, assignment, constraints):
            assignment[var] = val
            stats["assignments"] += 1

            # Run forward checking
            pruned_domains = forward_check(var, val, domains, assignment, constraints)
            if pruned_domains is not None:
                result = backtrack_fc(assignment, pruned_domains, constraints, stats)
                if result is not None:
                    return result

            # Backtrack
            assignment.pop(var)
            stats["backtracks"] += 1

    return None
