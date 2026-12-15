def closure(target, parents):
    visiting, done = set(), set()
    def visit(node):
        if node in visiting:
            raise ValueError('Prerequisite cycle detected')
        if node in done:
            return
        visiting.add(node)
        for parent in sorted(parents.get(node, [])):
            visit(parent)
        visiting.remove(node)
        done.add(node)
    visit(target)
    return done - {target}


def plan(target, parents, completed):
    closure(target, parents)
    result = []
    visited = set()
    def visit(node):
        if node in visited:
            return
        for parent in sorted(parents.get(node, [])):
            visit(parent)
        visited.add(node)
        if node not in completed:
            result.append(node)
    if target not in completed:
        visit(target)
    return result


def recommend(courses, parents, completed, interests):
    result = []
    for course in courses:
        if course['id'] in completed or closure(course['id'], parents) - completed:
            continue
        matches = sorted(set(course['topics']) & set(interests))
        result.append(dict(course, score=len(matches), matching_topics=matches,
                           explanation=('Matches: ' + ', '.join(matches) if matches else 'No interest match; eligible to explore') + '. All prerequisites completed.'))
    return sorted(result, key=lambda c: (-c['score'], c['code']))
