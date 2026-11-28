# Jinja2 Templating — Complete Notes

**Tested with:** Flask 3.1, Jinja2 3.1. Every output in the comments was produced by running the code.
**Display note:** when a list or dict is printed with `{{ ... }}`, the quotes are auto-escaped to `&#39;` in the HTML source. The browser shows them as `'`, and the comments below show the browser view.

---

## Table of Contents

1. What Is Jinja2
2. Delimiters
3. Variables and Attribute Access
4. Undefined Values and `default`
5. Expressions and Operators
6. Conditionals
7. Loops
8. Filters
9. Tests (`is` operator)
10. Setting Variables, Scope, `with`, `namespace`
11. Macros
12. Importing Macros
13. Template Inheritance
14. Including Templates
15. Escaping and `safe`
16. Whitespace Control
17. Raw Blocks and Literal Delimiters
18. Global Functions
19. Slicing
20. Flask Template Context (`request`, `session`, `g`, `config`, flash)
21. `url_for()` in Templates
22. Custom Filters, Tests, Globals, Context Processors
23. Environment Options and Extensions
24. Security: XSS and SSTI
25. Using Jinja2 Without Flask
26. Full Example
27. Common Errors and Edge Cases
28. Cheat Sheet

---

## 1. What Is Jinja2

Jinja2 is the default templating engine used by Flask to generate dynamic HTML. Instead of building HTML inside Python strings, you write `.html` files containing special syntax, and Jinja2 replaces it with real Python data at request time.

**Syntax (Flask side):**

```python
return render_template("page.html", variable_name=value)
```

- **Location:** template files live in a folder named exactly `templates/`, next to the Flask app file. `render_template()` looks there automatically.
- **What templates can do:** print variables, loop, branch on conditions, reuse layouts, define reusable HTML functions (macros), and transform values with filters.
- **Rendering flow:** view function passes data, Jinja2 loads the file, evaluates every `{{ }}` and `{% %}`, and returns the final HTML string, which Flask wraps in a response.
- **Compiled and cached:** Jinja2 compiles each template to Python code once and caches it.
- **Missing file:** raises `jinja2.exceptions.TemplateNotFound`.

```python
@app.route("/<name>")
def welcome(name):
    return render_template("welcome.html", name=name)
```

```html
<!-- templates/welcome.html -->
<h1>Welcome, {{ name }}!</h1>
<!-- Output for /Alice: Welcome, Alice! -->
```

---

## 2. Delimiters

Jinja2 uses three delimiter types, each with its own job.

| Delimiter | Name | Purpose |
|---|---|---|
| `{{ ... }}` | Expression | Prints a value into the page |
| `{% ... %}` | Statement | Logic: loops, conditions, inheritance, macros |
| `{# ... #}` | Comment | Notes for developers, never rendered |

```html
{{ username }}                  <!-- prints a variable -->
{% if user %} ... {% endif %}   <!-- logic block -->
{# This is a comment, not visible in the page #}
```

```python
# render_template_string("A{# hidden #}B<!-- visible -->")
# -> AB<!-- visible -->
```

- **Jinja comment vs HTML comment:** `{# #}` is removed completely and never reaches the browser. An HTML `<!-- -->` comment is sent to the browser and is visible in page source.
- **Variables inside HTML comments are still evaluated:** `<!-- {{ x }} -->` with `x="leaks"` outputs `<!-- leaks -->`. Never put secrets there.
- **Variables inside Jinja comments are not evaluated:** `{# {{ x }} #}` outputs nothing.
- **Multi-line and commenting out code:** `{# {% if x %}no{% endif %} #}` disables a whole block.

---

## 3. Variables and Attribute Access

**Syntax:**

```html
{{ variable_name }}
{{ obj.attribute }}
{{ dict_or_list['key_or_index'] }}
```

```python
user = {"name": "Alice", "tags": ["a", "b"]}
```

```html
{{ user.name }}                   <!-- Alice -->
{{ user['name'] }}                <!-- Alice -->
{{ user.tags[0] }}                <!-- a -->
{{ user.tags[-1] }}               <!-- b -->
{{ user.name.upper() }}           <!-- ALICE -->
{{ 'alice'.capitalize() }}        <!-- Alice -->
```

```python
class Person:
    name = "Bob"
    def hello(self, g): return "hi " + g
```

```html
{{ p.name }} {{ p.hello('x') }}   <!-- Bob hi x -->
```

- **Dot lookup:** `foo.bar` tries the attribute first, then the dictionary key.
- **Bracket lookup:** `foo['bar']` tries the key first, then the attribute.
- **Method calls work:** call Python methods with parentheses and arguments.
- **Edge case, a key named like a dict method:** with `d = {"items": "ITEMS-KEY"}`, `d.items` is the **method** (callable), while `d['items']` is the value `ITEMS-KEY`. Use brackets for such keys.
- **Numbers:** `{{ 2.50 }}` prints `2.5`.
- **`None` prints the text `None`.**
- **Missing variable prints nothing:** `[{{ nothing }}]` gives `[]` (see section 4).

---

## 4. Undefined Values and `default`

**Syntax:**

```html
{{ variable | default("fallback") }}
{{ variable | default("fallback", true) }}
```

```html
{{ nothing | default('N/A') }}          <!-- N/A -->
{{ nothing | d('alias') }}              <!-- alias  (d is a short alias) -->
{{ val | default('N/A') }}              <!-- None   (val is None: NOT replaced) -->
{{ val | default('N/A', true) }}        <!-- N/A    (val is None, boolean=true) -->
{{ val | default('N/A', true) }}        <!-- N/A    (val is "") -->
```

- **Default behavior:** a missing variable or missing attribute renders as an empty string without an error (`[{{ user.nothing }}]` gives `[]`).
- **`default(x)`** replaces only **undefined** values. A variable that exists but is `None` or `""` is not replaced.
- **`default(x, true)`** (second argument `boolean`) also replaces any false value: `None`, `""`, `0`, `[]`.
- **Chained access fails:** reading an attribute of an undefined value raises `UndefinedError`.

```html
{{ nothing.attr }}                       <!-- UndefinedError: 'nothing' is undefined -->
{{ user.email | default('n/a') }}        <!-- n/a  (user exists, email missing) -->
{{ user.email.domain | default('n/a') }} <!-- UndefinedError: default cannot rescue a chained access -->
```

- **Undefined behavior by operation:**

| Operation on an undefined value | Result |
|---|---|
| Print `{{ nothing }}` | empty string |
| `{% if nothing %}` | false |
| `{{ nothing \| length }}` | `0` |
| `{% for x in nothing %}` | zero iterations |
| `{{ nothing + 1 }}` | `UndefinedError` |
| `{{ nothing \| int }}` | `UndefinedError` |
| `{{ nothing.attr }}` | `UndefinedError` |

### Undefined types

Set `app.jinja_env.undefined` to change what a missing value does.

```python
import jinja2
app.jinja_env.undefined = jinja2.StrictUndefined
```

| Class | `{{ nothing }}` | `{{ a.b.c }}` (a missing) | Use for |
|---|---|---|---|
| `Undefined` (default) | `` (empty) | `UndefinedError` | Normal use |
| `StrictUndefined` | `UndefinedError` | `UndefinedError` | Catch typos in development |
| `DebugUndefined` | `{{ nothing }}` (shown as text) | error | Seeing which variable is missing |
| `ChainableUndefined` | empty | empty (no error) | Deep optional data |

- **`StrictUndefined` still allows `default`:** `{{ nothing|default('ok') }}` gives `ok`.
- **Tip:** use `StrictUndefined` while developing so misspelled variable names fail loudly.

---

## 5. Expressions and Operators

Jinja2 expressions are close to Python and work inside `{{ }}` or `{% %}`.

### 5.1 Literals

| Literal | Example | Output |
|---|---|---|
| String | `{{ "a string" }}` | a string |
| Integer | `{{ 42 }}` | 42 |
| Float | `{{ 3.14 }}` | 3.14 |
| List | `{{ [1, 2, 3] }}` | [1, 2, 3] |
| Dict | `{{ {'k': 'v'} }}` | {'k': 'v'} |
| Tuple | `{{ (1, 2, 3) }}` | (1, 2, 3) |
| Boolean | `{{ true }}` `{{ false }}` | True False |
| None | `{{ none }}` | None |

- **Both cases work:** `true`/`True`, `false`/`False`, `none`/`None`. Lowercase is the Jinja style.

### 5.2 Math operators

| Expression | Result | Note |
|---|---|---|
| `5 + 3` | 8 | |
| `5 - 3` | 2 | |
| `5 * 3` | 15 | |
| `5 / 3` | 1.6666666666666667 | True division, always a float |
| `10 / 5` | 2.0 | Still a float |
| `5 // 3` | 1 | Floor division |
| `5 % 3` | 2 | Modulus |
| `5 ** 3` | 125 | Power |
| `1 + 2 * 3` | 7 | Normal precedence |
| `(1 + 2) * 3` | 9 | Parentheses |

### 5.3 Comparison operators

```html
{{ 5 == 5 }}   <!-- True  -->
{{ 5 != 3 }}   <!-- True  -->
{{ 5 > 3 }}    <!-- True  -->
{{ 5 < 3 }}    <!-- False -->
{{ 5 >= 5 }}   <!-- True  -->
{{ 5 <= 4 }}   <!-- False -->
{{ 1 < 2 < 3 }} <!-- True (chained comparison works) -->
```

### 5.4 Logical, membership and identity

```html
{% if x and y %} ... {% endif %}
{% if x or y %} ... {% endif %}
{% if not x %} ... {% endif %}
{% if "a" in ["a", "b", "c"] %} ... {% endif %}
{% if "z" not in letters %} ... {% endif %}
{% if x is none %} ... {% endif %}
```

### 5.5 Strings

```html
{{ 'a' ~ 1 ~ 'b' }}             <!-- a1b  (~ joins and converts to string) -->
{{ 'a' + 'b' }}                 <!-- ab   (+ needs both sides the same kind) -->
{{ 'ab' * 2 }}                  <!-- abab -->
{{ 'abc'[1] }}                  <!-- b -->
{{ "{}-{}".format('a', 'b') }}  <!-- a-b -->
{{ 'Hello %s'|format('Al') }}   <!-- Hello Al -->
```

- **Use `~` to build strings from mixed types.** Mixing a string and a number with `+` raises a `TypeError`.
- **Filters bind tighter than operators:** `{{ '5'|int + 1 }}` gives `6`.
- **Float precision is Python's:** `{{ 0.1 + 0.2 }}` gives `0.30000000000000004`. Use `|round(2)`.

### 5.6 Ternary (inline if)

**Syntax:** `{{ value_if_true if condition else value_if_false }}`

```html
{{ "Active" if is_logged_in else "Inactive" }}   <!-- Active -->
[{{ 'x' if off }}]                               <!-- []  (no else: empty string) -->
{{ 'a' if x == 1 else 'b' if x == 2 else 'c' }}  <!-- b (x = 2, chained) -->
{{ (title if title else 'Untitled')|upper }}     <!-- UNTITLED (title = "") -->
```

- **Without `else`:** the false case renders as empty, not an error.
- **Parentheses before a filter:** `(a if b else c)|upper` applies the filter to the whole result.

---

## 6. Conditionals

**Syntax:**

```html
{% if condition %}
    ...
{% elif other_condition %}
    ...
{% else %}
    ...
{% endif %}
```

```python
return render_template("status.html", is_logged_in=True)
```

```html
{% if is_logged_in %}
    <p>Welcome back!</p>
{% else %}
    <p>Please log in.</p>
{% endif %}
<!-- Output: Welcome back! -->
```

```html
{% if n > 5 %}big{% elif n > 2 %}mid{% else %}small{% endif %}
<!-- n=8 -> big,  n=3 -> mid,  n=1 -> small -->
```

- **Falsy values:** `None`, `False`, `0`, `""`, `[]`, `{}`, and undefined variables are all false. `{% if items %}` with `items = []` takes the `else` branch.
- **Combine with `and`, `or`, `not`:** `{% if a and not b %}`.
- **Tests work in conditions:** `{% if name is defined %}` (see section 9).
- **`elif`, not `else if`:** the keyword is `elif`.
- **No scope:** variables set inside `{% if %}` stay visible after `{% endif %}` (section 10).

---

## 7. Loops

### 7.1 Basic `for`

**Syntax:**

```html
{% for item in list_name %}
    {{ item }}
{% endfor %}
```

```python
@app.route("/about")
def about():
    sites = ['twitter', 'facebook', 'instagram', 'whatsapp']
    return render_template("about.html", sites=sites)
```

```html
<ul>
{% for site in sites %}
    <li>{{ site }}</li>
{% endfor %}
</ul>
<!-- Output: each site as a bullet point -->
```

- **Works on any iterable:** lists, tuples, dicts, strings (`{% for c in 'abc' %}` gives `a`, `b`, `c`), and `range()`.
- **Loop variable is local:** after `{% endfor %}`, the item name is no longer available (`[{{ i }}]` outputs `[]`).
- **Nested loops** work normally: `{% for i in [1,2] %}{% for j in [1,2] %}{{ i }}{{ j }} {% endfor %}{% endfor %}` gives `11 12 21 22`.

### 7.2 The `loop` variable

Inside every `for` block Jinja2 provides a special `loop` object.

```html
{% for site in sites %}
    <p>{{ loop.index }}: {{ site }}</p>
{% endfor %}
<!-- 1: twitter, 2: facebook, 3: instagram, 4: whatsapp -->
```

| Property | Meaning | Output (4 items) |
|---|---|---|
| `loop.index` | Current iteration, starts at 1 | `1 2 3 4` |
| `loop.index0` | Current iteration, starts at 0 | `0 1 2 3` |
| `loop.revindex` | Iterations remaining, ends at 1 | `4 3 2 1` |
| `loop.revindex0` | Iterations remaining, ends at 0 | `3 2 1 0` |
| `loop.first` | `True` on the first iteration | |
| `loop.last` | `True` on the last iteration | |
| `loop.length` | Total number of items | `4` |
| `loop.cycle(a, b)` | Alternates between the arguments | `odd even odd even` |
| `loop.changed(value)` | `True` if value differs from the previous iteration | |
| `loop.previtem` | Previous item (undefined on the first) | |
| `loop.nextitem` | Next item (undefined on the last) | |
| `loop.depth` / `loop.depth0` | Nesting level in recursive loops (1-based / 0-based) | |

```html
{% for s in sites %}{{ s }}{% if not loop.last %}, {% endif %}{% endfor %}
<!-- twitter, facebook, instagram, whatsapp  (no trailing comma) -->

{% for u in users %}{% if loop.changed(u.role) %}[{{ u.role }}]{% endif %}{{ u.name }} {% endfor %}
<!-- [admin]Alice [user]Bob [admin]Cara -->

{% for n in [1,2,3] %}{{ loop.previtem|default('-') }}<{{ n }}>{{ loop.nextitem|default('-') }} {% endfor %}
<!-- -<1>2 1<2>3 2<3>- -->
```

- **Zebra stripes:** `<tr class="{{ loop.cycle('odd', 'even') }}">`.
- **`loop.length` on a string** counts characters (`'abc'` gives `3`).

### 7.3 Looping over dictionaries

**Syntax:**

```html
{% for key, value in my_dict.items() %}
    {{ key }}: {{ value }}
{% endfor %}
```

```python
return render_template("profile.html", user_info={"name": "Alice", "role": "Developer"})
```

```html
<ul>
{% for key, value in user_info.items() %}
    <li>{{ key }}: {{ value }}</li>
{% endfor %}
</ul>
<!-- Output: name: Alice, role: Developer -->
```

| Loop | Result |
|---|---|
| `{% for k in d %}` | Keys only: `name;role;` |
| `{% for k, v in d.items() %}` | Pairs in insertion order |
| `{% for k, v in d\|items %}` | Same, as a filter (Jinja 3.1+) |
| `{% for k, v in d\|dictsort %}` | Pairs sorted by key: `a=1;b=2;` |
| `d.keys()\|list` / `d.values()\|list` | `['b', 'a']` / `[2, 1]` |

- **Tuple unpacking** works for any list of pairs: `{% for name, age in pairs %}`.

### 7.4 `else` on a loop

The `else` block runs only when the loop has **zero** iterations.

```html
{% for item in items %}
    {{ item }}
{% else %}
    <p>No items found.</p>
{% endfor %}
<!-- items = []     -> No items found. -->
<!-- items = [1, 2] -> 12 -->
```

### 7.5 Filtering inside a loop

```html
{% for user in users if user.active %}
    {{ user.name }}
{% endfor %}
<!-- Only users where active is True: Alice Cara -->
```

- **`loop.index` and `loop.length` count only the items that pass the filter** (`1/2 2/2` for two active users out of three).

### 7.6 Recursive loops

For nested data such as categories with subcategories, add `recursive` and call `loop(children)`.

```html
{% for item in tree recursive %}
    <li>{{ item.name }}
        {% if item.children %}
            <ul>{{ loop(item.children) }}</ul>
        {% endif %}
    </li>
{% endfor %}
```

```html
{% for n in tree recursive %}{{ n.name }}({{ loop.depth }}){% if n.children %}[{{ loop(n.children) }}]{% endif %}{% endfor %}
<!-- A(1)[A1(2)]B(1) -->
```

### 7.7 `break` and `continue`

They do not exist by default. Using them raises `TemplateSyntaxError: Encountered unknown tag 'break'`. Enable the loop controls extension first.

```python
app.jinja_env.add_extension("jinja2.ext.loopcontrols")
```

```html
{% for i in range(10) %}{% if i == 3 %}{% break %}{% endif %}{{ i }}{% endfor %}
<!-- 012 -->
{% for i in range(5) %}{% if i is odd %}{% continue %}{% endif %}{{ i }}{% endfor %}
<!-- 024 -->
```

- **Alternative without the extension:** filter the loop (`{% for x in items if x.ok %}`) or use `|select`.

---

## 8. Filters

**Definition:** filters transform a value using the pipe `|`, like piping in Linux. They format output without Python logic in the template.

**Syntax:**

```html
{{ variable | filter_name }}
{{ variable | filter_name(argument) }}
{{ variable | filter1 | filter2 }}
```

```html
{{ "hello world" | capitalize }}   <!-- Hello world -->
{{ "HELLO" | lower }}              <!-- hello -->
{{ [1, 2, 3] | length }}           <!-- 3 -->
{{ 3.14159 | round(2) }}           <!-- 3.14 -->
{{ nothing | default("N/A") }}     <!-- N/A -->
{{ "  Hello  " | trim | upper | center(11) }}   <!-- "   HELLO   " (chained left to right) -->
```

- **Chaining:** filters apply left to right; the output of one is the input of the next.
- **Arguments** go in parentheses: `truncate(15)`, `join(", ")`.
- **Filters on undefined values:** `nothing|upper` gives empty and `nothing|length` gives `0`, but `nothing|int` raises `UndefinedError`.
- **Unknown filter name:** `TemplateAssertionError: No filter named 'nope'`.

### 8.1 String filters

| Filter | Example | Output |
|---|---|---|
| `capitalize` | `"hello WORLD"\|capitalize` | Hello world |
| `title` | `"hello world"\|title` | Hello World |
| `upper` / `lower` | `"Ab"\|upper`, `"Ab"\|lower` | AB, ab |
| `trim` | `"  x  "\|trim` | x |
| `replace(old, new, count)` | `"a-b-c"\|replace("-", " ")` | a b c |
| | `"a-b-c"\|replace("-", " ", 1)` | a b-c |
| `truncate(n)` | `"The quick brown fox jumps over"\|truncate(15)` | The quick... |
| `truncate(n, true)` | same, `killwords=true` | The quick br... |
| `truncate(n, true, "~")` | custom ending | The quick brow~ |
| `center(width)` | `"x"\|center(5)` | `  x  ` |
| `indent(n)` | `"a\nb"\|indent(2)` | `a` then `  b` (first line is not indented) |
| `wordwrap(n)` | `"aaa bbb ccc ddd"\|wordwrap(7)` | `aaa bbb` then `ccc ddd` |
| `wordcount` | `"a b c"\|wordcount` | 3 |
| `striptags` | `"<b>Hi</b> there"\|striptags` | Hi there |
| `format` | `"%s is %d"\|format("Al", 3)` | Al is 3 |
| `string` | `5\|string` | 5 (as text) |
| `urlencode` | `"a b&c/d"\|urlencode` | a%20b%26c/d |

- **`truncate`** cuts at a word boundary by default and only truncates if the text is longer than the limit plus a small leeway.

### 8.2 List and sequence filters

| Filter | Example | Output |
|---|---|---|
| `length` | `[1,2,3]\|length`, `"abc"\|length`, `{"a":1}\|length` | 3, 3, 1 |
| `first` / `last` | `[1,2,3]\|first`, `[1,2,3]\|last`, `"abc"\|first` | 1, 3, a |
| `join(sep)` | `[1,2,3]\|join(", ")` | 1, 2, 3 |
| `join(sep, attribute=)` | `users\|join(", ", attribute="name")` | Alice, Bob, Cara |
| `sort` | `[3,1,2]\|sort` | [1, 2, 3] |
| `sort(reverse=true)` | `[3,1,2]\|sort(reverse=true)` | [3, 2, 1] |
| `sort(attribute=)` | `users\|sort(attribute="age")\|map(attribute="name")\|join(",")` | Bob,Alice,Cara |
| `sort` (case) | `["b","B","a"]\|sort` | ['a', 'b', 'B'] |
| `sort(case_sensitive=true)` | `["b","B","a"]\|sort(case_sensitive=true)` | ['B', 'a', 'b'] |
| `reverse` | `"abc"\|reverse`, `[1,2,3]\|reverse\|list` | cba, [3, 2, 1] |
| `unique` | `[1,1,2,2,3]\|unique\|list` | [1, 2, 3] |
| `sum` | `[1,2,3]\|sum`, `users\|sum(attribute="age")` | 6, 90 |
| `min` / `max` | `[3,1,2]\|min`, `[3,1,2]\|max` | 1, 3 |
| `list` | `"abc"\|list` | ['a', 'b', 'c'] |
| `batch(n)` | `[1,2,3,4,5]\|batch(2)\|list` | [[1, 2], [3, 4], [5]] |
| `batch(n, fill)` | `[1,2,3]\|batch(2, 0)\|list` | [[1, 2], [3, 0]] |
| `slice(n)` | `[1,2,3,4]\|slice(2)\|list` | [[1, 2], [3, 4]] |

- **`sort` is case-insensitive by default.**
- **`reverse`, `unique`, `batch`, `slice`, `map`, `select` return iterators:** add `|list` to print them or use them twice.
- **`batch`** is the standard way to build grid rows (3 cards per row).

### 8.3 Number filters

| Filter | Example | Output |
|---|---|---|
| `round(n)` | `3.14159\|round(2)` | 3.14 |
| `round` | `3.7\|round` | 4.0 (a float) |
| `round(0, "ceil")` | `3.2\|round(0,"ceil")` | 4.0 |
| `round(0, "floor")` | `3.8\|round(0,"floor")` | 3.0 |
| `int` | `"42"\|int`, `3.7\|round\|int` | 42, 4 |
| `int(default)` | `"x"\|int(0)` | 0 |
| `float` | `"3.5"\|float`, `7\|float` | 3.5, 7.0 |
| `abs` | `(-3)\|abs` | 3 |
| `filesizeformat` | `1536\|filesizeformat` | 1.5 kB |
| | `1048576\|filesizeformat` | 1.0 MB |
| | `1536\|filesizeformat(true)` | 1.5 KiB (binary units) |

- **`round` always returns a float.** Add `|int` for a whole number.

### 8.4 Selecting and mapping filters

```python
users = [
  {"name": "Alice", "age": 30, "role": "admin", "active": True},
  {"name": "Bob",   "age": 25, "role": "user",  "active": False},
  {"name": "Cara",  "age": 35, "role": "admin", "active": True},
]
```

| Filter | Example | Output |
|---|---|---|
| `map(attribute=)` | `users\|map(attribute="name")\|list` | ['Alice', 'Bob', 'Cara'] |
| `map("filter")` | `["a","b"]\|map("upper")\|list` | ['A', 'B'] |
| `select("test")` | `[1,2,3,4]\|select("even")\|list` | [2, 4] |
| `reject("test")` | `[1,2,3,4]\|reject("even")\|list` | [1, 3] |
| `select` (no test) | `[0,1,"",2,none]\|select\|list` | [1, 2] (keeps truthy) |
| `selectattr("attr")` | `users\|selectattr("active")\|map(attribute="name")\|list` | ['Alice', 'Cara'] |
| `selectattr("attr","op",v)` | `users\|selectattr("age","gt",28)\|map(attribute="name")\|list` | ['Alice', 'Cara'] |
| `rejectattr("attr")` | `users\|rejectattr("active")\|map(attribute="name")\|list` | ['Bob'] |
| `groupby("attr")` | see below | `admin=Alice/Cara;user=Bob;` |

```html
{% for role, items in users|groupby("role") %}
    {{ role }}={{ items|map(attribute="name")|join("/") }};
{% endfor %}
<!-- admin=Alice/Cara;user=Bob; -->
```

- **`map` and `select` families work on dicts too:** attribute lookup falls back to the key.

### 8.5 Dictionary filters

| Filter | Example | Output |
|---|---|---|
| `dictsort` | `{"b":2,"a":1}\|dictsort` | [('a', 1), ('b', 2)] |
| `dictsort(by="value")` | `{"b":2,"a":3}\|dictsort(by="value")` | [('b', 2), ('a', 3)] |
| `items` | `{"b":2,"a":1}\|items` | pairs in insertion order |
| `attr("name")` | `p\|attr("name")` | Bob |

### 8.6 HTML, URL and JSON filters

| Filter | Example | Output |
|---|---|---|
| `safe` | `"<b>x</b>"\|safe` | `<b>x</b>` (not escaped) |
| `e` / `escape` | `"<b>"\|e` | `&lt;b&gt;` |
| `forceescape` | `"<b>"\|safe\|forceescape` | `&lt;b&gt;` |
| `tojson` | `{"a":[1,2],"b":"<x>"}\|tojson` | `{"a": [1, 2], "b": "<x>"}` |
| `xmlattr` | `<a{{ {"class":"btn","id":"x"}\|xmlattr }}>` | `<a class="btn" id="x">` |
| `pprint` | `{"a":1}\|pprint` | {'a': 1} (for debugging) |

- **`tojson`** produces valid JSON with `<`, `>`, `&` and `'` escaped, so it is safe inside `<script>` and in single-quoted attributes (section 15).

### 8.7 The `filter` block

Apply a filter to a whole block of template content.

**Syntax:**

```html
{% filter filter_name %} ... {% endfilter %}
```

```html
{% filter upper %}hello {{ name }}{% endfilter %}           <!-- HELLO ALICE -->
{% filter replace("a", "4") %}banana{% endfilter %}         <!-- b4n4n4 -->
{% filter upper|center(9) %}hi{% endfilter %}               <!-- "    HI   " -->
```

---

## 9. Tests (`is` operator)

**Definition:** filters change a value, while **tests** check a condition about a value and return `True` or `False`. They are mostly used in `if` statements.

**Syntax:**

```html
{% if variable is test_name %} ... {% endif %}
{% if variable is test_name(argument) %} ... {% endif %}
{% if variable is not test_name %} ... {% endif %}
```

```html
{% if name is defined %}
    <p>Hello, {{ name }}!</p>
{% else %}
    <p>Name not provided.</p>
{% endif %}
<!-- no name -> Name not provided.   name="Alice" -> Hello, Alice! -->

{% if number is even %}<p>{{ number }} is even</p>{% endif %}   <!-- number=4 -> 4 is even -->
```

| Test | Checks | Example | Result |
|---|---|---|---|
| `defined` / `undefined` | Variable exists | `x is defined`, `y is undefined` | True |
| `none` | Value is `None` | `n is none` | True |
| `even` / `odd` | Parity | `4 is even`, `5 is odd` | True |
| `divisibleby(n)` | Divisible | `9 is divisibleby 3` / `9 is divisibleby(2)` | True / False |
| `string` | Is text | `s is string` | True |
| `number` / `integer` / `float` | Numeric type | `3 is number`, `3.5 is float` | True |
| `iterable` | Can be looped | `[1] is iterable` | True |
| `sequence` | Is a sequence | `[1] is sequence` | True |
| `mapping` | Is a dict | `{} is mapping` | True |
| `callable` | Can be called | `f is callable` | True |
| `sameas(x)` | Same object | `a is sameas a` | True |
| `eq` / `ne` | Equal / not equal | `3 is eq 3`, `3 is ne 4` | True |
| `gt` / `ge` / `lt` / `le` | Comparison | `3 is gt 2`, `3 is lt 2` | True, False |
| `in(seq)` | Membership | `"a" is in ["a","b"]` | True |
| `upper` / `lower` | Letter case | `"A" is upper` | True |
| `true` / `false` | Is exactly the boolean | `true is true` | True |
| `boolean` | Is a boolean type | `true is boolean`, `1 is boolean` | True, False |
| `escaped` | Is safe markup | `"<b>"\|safe is escaped` | True |
| `filter` / `test` | Name exists | `"upper" is filter`, `"nope" is test` | True, False |

- **Negate with `is not`:** `x is not none`, or `not x is none` (both True for `x = 1`).
- **`is true` is strict:** `1 is true` is `False` and `0 is false` is `False`. Use plain `{% if x %}` for truthiness.
- **`defined` is the standard guard** for optional variables passed from Flask.
- **Custom tests** are covered in section 22.

---

## 10. Setting Variables, Scope, `with`, `namespace`

### 10.1 `set`

**Syntax:** `{% set variable_name = value %}`

```html
{% set total = 10 + 5 %}<p>{{ total }}</p>                       <!-- 15 -->
{% set a, b = 1, 2 %}{{ a }}{{ b }}                              <!-- 12 -->
{% set colors = ['red', 'green'] %}{{ colors|join('+') }}        <!-- red+green -->
{% set full = first ~ ' ' ~ last %}{{ full }}                    <!-- Al Bo -->
```

- **Use for:** temporary values, calculations, shortening long expressions.
- **`set` shadows a context variable** of the same name for the rest of the scope.

**Block form** captures rendered content (optionally filtered):

```html
{% set greeting %}Hello {{ name }}{% endset %}[{{ greeting }}]   <!-- [Hello Alice] -->
{% set g | upper %}hello{% endset %}{{ g }}                       <!-- HELLO -->
```

### 10.2 Scope rules

| Construct | Creates a new scope? | Result |
|---|---|---|
| `{% if %}` | No | `{% if true %}{% set x = 1 %}{% endif %}{{ x }}` gives `1` |
| `{% for %}` | Yes | A `set` inside a loop does not change an outer variable |
| `{% with %}` | Yes | Variables vanish at `{% endwith %}` |
| `{% macro %}` | Yes | Own local scope |
| `{% block %}` | Yes | Own scope (see `scoped`, section 13) |

```html
{% set total = 0 %}
{% for n in [1, 2, 3] %}{% set total = total + n %}{% endfor %}
{{ total }}    <!-- 0  (the set inside the loop is lost) -->
```

### 10.3 `namespace` — updating values across loop iterations

**Syntax:**

```html
{% set ns = namespace(name=initial_value) %}
{% set ns.name = new_value %}
```

```html
{% set ns = namespace(total=0) %}
{% for n in [1, 2, 3] %}
    {% set ns.total = ns.total + n %}
{% endfor %}
{{ ns.total }}    <!-- 6 -->
```

```html
{% set ns = namespace(found=false) %}
{% for n in [1, 2, 3] %}{% if n == 2 %}{% set ns.found = true %}{% endif %}{% endfor %}
{{ ns.found }}    <!-- True -->
```

- **Why it works:** you change an attribute of an object, not rebind a variable.
- **Use for:** running totals, "found" flags, counters.

### 10.4 `with` — local scope

**Syntax:**

```html
{% with variable_name = value %}
    ... variable_name is only usable here ...
{% endwith %}
```

```html
{% with a = 1, b = 2 %}{{ a + b }}{% endwith %}[{{ a }}]   <!-- 3[] -->
{% with %}{% set t = 5 %}{{ t }}{% endwith %}[{{ t }}]      <!-- 5[] -->
{% with name = 'Inner' %}{{ name }}{% endwith %} {{ name }} <!-- Inner Outer -->
```

- **Typical Flask use:** flash messages, so the `messages` variable does not leak into the rest of the page (section 20).
- **Also used with `include`:** `{% with user="Bob" %}{% include "navbar.html" %}{% endwith %}` passes `user` to the snippet.

---

## 11. Macros

**Definition:** a macro is a function for HTML. It accepts parameters and generates reusable markup, which keeps templates DRY.

**Syntax:**

```html
{% macro macro_name(param1, param2="default") %}
    ... use {{ param1 }} here ...
{% endmacro %}
```

```html
{% macro hi(n="World") %}Hello {{ n }}{% endmacro %}
{{ hi() }} | {{ hi("Alice") }} | {{ hi(n="Bob") }}
<!-- Hello World | Hello Alice | Hello Bob -->
```

- **Common uses:** form inputs, buttons, cards, navigation links, table rows.
- **Parameters:** positional, keyword, and default values.
- **Call it like a Python function:** `{{ macro_name(args) }}`.

### 11.1 Form input macro

```html
{% macro render_input(name, type="text", placeholder="") %}
    <div class="form-group">
        <label for="{{ name }}">{{ name.capitalize() }}</label>
        <input type="{{ type }}" name="{{ name }}" id="{{ name }}" placeholder="{{ placeholder }}">
    </div>
{% endmacro %}

<form action="/submit" method="POST">
    {{ render_input('username', placeholder='Enter your username') }}
    {{ render_input('email', type='email', placeholder='Enter your email') }}
    {{ render_input('password', type='password', placeholder='Enter your password') }}
    <button type="submit">Register</button>
</form>
```

```html
<!-- Rendered (first field): -->
<div class="form-group">
    <label for="username">Username</label>
    <input type="text" name="username" id="username" placeholder="Enter your username">
</div>
```

### 11.2 Extra arguments: `varargs` and `kwargs`

```html
{% macro extras(a) %}{{ a }}|{{ varargs }}|{{ kwargs }}{% endmacro %}
{{ extras("a", 1, 2, k=3) }}
<!-- a|(1, 2)|{'k': 3} -->
```

- **`varargs`** holds extra positional arguments and **`kwargs`** holds extra keyword arguments. They exist only when the macro body uses them.
- **Without them,** passing too many arguments raises `TypeError: macro 'm' takes not more than 1 argument(s)`.
- **Missing arguments** are undefined, so `{{ m() }}` for `m(a)` prints an empty string.
- **Introspection:** `{{ foo.name }}` gives `foo` and `{{ foo.arguments }}` gives `('a', 'b')`.

### 11.3 `call` blocks and `caller()`

Pass a block of content into a macro.

**Syntax:**

```html
{% macro wrapper(title) %} ... {{ caller() }} ... {% endmacro %}
{% call wrapper("Title") %} content {% endcall %}
```

```html
{% macro card(title) %}<div><h3>{{ title }}</h3>{{ caller() }}</div>{% endmacro %}
{% call card("Title") %}BODY{% endcall %}
<!-- <div><h3>Title</h3>BODY</div> -->
```

**With arguments passed back to the call block:**

```html
{% macro listing(items) %}{% for i in items %}{{ caller(i) }}{% endfor %}{% endmacro %}
{% call(item) listing(['a', 'b']) %}<{{ item }}>{% endcall %}
<!-- <a><b> -->
```

### 11.4 Macros and escaping

```html
{% macro b(x) %}<b>{{ x }}</b>{% endmacro %}
{{ b("<i>") }}
<!-- <b>&lt;i&gt;</b> -->
```

- **The macro's own HTML is trusted** (not double-escaped), but **arguments are still escaped** inside it.
- **A macro defined in the same file sees the whole template context**, including variables passed from Flask. Imported macros do not (section 12).

---

## 12. Importing Macros

Keep macros in a separate file and import them.

**Syntax:**

```html
{% import "macros.html" as m %}
{% from "macros.html" import macro_name %}
{% from "macros.html" import macro_name as alias %}
```

```html
{% import "macros.html" as m %}{{ m.render_input("x") }}
<!-- <input type="text" name="x" placeholder=""> -->

{% from "macros.html" import render_input %}{{ render_input("email", type="email") }}
{% from "macros.html" import render_input as inp %}{{ inp("y") }}
```

- **`import ... as m`** gives a namespace; call with `m.macro_name()`.
- **`from ... import`** brings macros in directly, with optional `as` aliases.
- **Imported file path** is relative to `templates/`.

### 12.1 Context rules for imports

By default an imported template does **not** receive the current context. Add `with context` to share it.

```html
{% from "macros.html" import show_user %}{{ show_user() }}                <!-- [] -->
{% from "macros.html" import show_user with context %}{{ show_user() }}   <!-- [Alice] -->
```

| Available inside an imported macro | Without context | With context |
|---|---|---|
| Variables passed by `render_template` (`user`) | No | Yes |
| Context-processor variables (`site_name`) | No | Yes |
| Flask globals: `request`, `session`, `g`, `config`, `url_for`, `get_flashed_messages` | **Yes** | Yes |

- **Rule of thumb:** pass data to imported macros as **arguments**, and add `with context` only when you truly need the page context.

---

## 13. Template Inheritance

**Definition:** inheritance defines a base layout once and lets child pages fill in only what changes. Changing the navbar in the base updates every page.

**Syntax (base):**

```html
{% block name %}default content{% endblock %}
```

**Syntax (child):**

```html
{% extends "base.html" %}
{% block name %}child content{% endblock %}
```

**`templates/base.html`:**

```html
<!DOCTYPE html>
<html>
<head><title>{% block title %}My Site{% endblock %}</title></head>
<body>
    <nav>My Website</nav>
    {% block content %}{% endblock %}
</body>
</html>
```

**`templates/about.html`:**

```html
{% extends "base.html" %}
{% block title %}About Us{% endblock %}
{% block content %}
    <h1>About Us</h1>
{% endblock %}
<!-- Final output combines the nav from base.html + the h1 from about.html -->
```

- **`{% block title %}My Site{% endblock %}`** creates a placeholder with a **default**. A child that does not override it keeps `My Site` in the browser tab. A child that overrides it (`About Us`) replaces the default.
- **`{% block content %}{% endblock %}`** creates an empty placeholder. Child pages put their page body there.
- **`extends` must be the first tag** in the child file.
- **Content outside blocks in a child is ignored:** `{% extends "base.html" %}STRAY{% block title %}T{% endblock %}` outputs no `STRAY`.
- **Block names must be unique** in one file: defining one twice raises `TemplateAssertionError: block 'a' defined twice`.
- **Naming the end tag is allowed:** `{% endblock content %}`.
- **Child not overriding a block** inherits the parent's default (`empty child` renders the parent with `My Site`, `BASE`, `FOOT`).

### 13.1 `super()` — extend instead of replace

```html
<!-- base.html -->
{% block content %}<p>Base content</p>{% endblock %}

<!-- child.html -->
{% extends "base.html" %}
{% block content %}
    {{ super() }}
    <p>Additional child content</p>
{% endblock %}
<!-- Both "Base content" AND "Additional child content" appear -->
```

### 13.2 Multi-level inheritance

```html
<!-- grandchild.html -->
{% extends "child.html" %}
{% block content %}{{ super() }}+GRAND{% endblock %}
<!-- With child.html adding +CHILD to base: BASE+CHILD+GRAND -->
```

### 13.3 `self` — reuse a block elsewhere in the page

```html
{% block title %}Home{% endblock %}
<h1>{{ self.title() }}</h1>
<!-- Home  /  <h1>Home</h1> -->
```

### 13.4 `required` blocks

A base can force children to define a block.

```html
<!-- req_base.html -->
{% block body required %}{% endblock %}
<!-- A child that defines it -> OK.  A child that does not -> TemplateRuntimeError: Required block 'body' not found -->
```

### 13.5 `scoped` blocks

A block inside a loop cannot see the loop variable unless it is marked `scoped`.

```html
<!-- base -->  {% for i in [1,2] %}{% block item scoped %}{{ i }}{% endblock %}{% endfor %}
<!-- child -->  {% block item %}<{{ i }}>{% endblock %}
<!-- scoped:      <1><2> -->
<!-- not scoped:  <><>   (i is not visible inside the child block) -->
```

### 13.6 Dynamic parent

```html
{% extends layout %}                                   <!-- layout = "base.html" -->
{% extends "child.html" if fancy else "base.html" %}   <!-- conditional parent -->
```

---

## 14. Including Templates

**Definition:** `include` inserts one template's rendered content at the exact place of the tag. It is for reusable snippets ("partials"): navbars, footers, sidebars, alert banners.

**Syntax:**

```html
{% include "filename.html" %}
```

```html
<!-- templates/navbar.html -->
<nav>{{ user }}</nav>

<!-- templates/index.html -->
{% include "navbar.html" %}
<h1>Welcome to the homepage</h1>
<!-- With user="Alice": <nav>Alice</nav> then the h1 -->
```

| Feature | `extends` / `block` | `include` |
|---|---|---|
| Purpose | Template inheritance | Component insertion |
| How it works | Base skeleton, child fills named blocks | Pre-built snippet pasted in place |
| Direction | Child points to parent | Page pulls in a snippet |
| Best for | Page layouts | Navbar, footer, sidebar, banners |

```html
{% include "navbar.html" %}                          <!-- sees the current context: <nav>Alice</nav> -->
{% include "navbar.html" without context %}          <!-- <nav></nav>  (no variables) -->
{% for i in [1,2] %}{% include "item.html" %}{% endfor %}   <!-- [1][2] (loop variable is visible) -->
{% include "partials/footer.html" %}                 <!-- subfolder path is relative to templates/ -->
{% include "nope.html" %}                            <!-- TemplateNotFound -->
[{% include "nope.html" ignore missing %}]           <!-- [] -->
{% include ["nope.html", "navbar.html"] %}           <!-- first template that exists is used -->
{% include tpl %}                                    <!-- template name from a variable -->
{% with user = "Bob" %}{% include "navbar.html" %}{% endwith %}   <!-- <nav>Bob</nav> -->
```

- **Included files see the current context by default,** including loop variables and context-processor variables.
- **`ignore missing`** silently skips a missing file.
- **A list** of names acts as a fallback chain.

---

## 15. Escaping and `safe`

**Definition:** Jinja2 automatically escapes HTML in variables, so tags in a variable show as plain text. This prevents XSS (cross-site scripting).

```python
return render_template("page.html", content="<b>Bold</b>")
```

```html
{{ content }}          <!-- &lt;b&gt;Bold&lt;/b&gt;  (shown as literal text, not bold) -->
{{ content | safe }}   <!-- <b>Bold</b>              (rendered as real bold HTML) -->
```

**Caution:** use `| safe` only on content you fully trust, never on raw user input.

| Tool | Example | Output |
|---|---|---|
| Auto-escape | `{{ x }}` with `<b>Bold</b>` | `&lt;b&gt;Bold&lt;/b&gt;` |
| `safe` | `{{ x\|safe }}` | `<b>Bold</b>` |
| `e` | `{{ x\|e }}` | `&lt;b&gt;Bold&lt;/b&gt;` |
| `e` on safe text | `{{ x\|safe\|e }}` | `<b>Bold</b>` (already safe, not changed) |
| `e` twice | `{{ x\|e\|e }}` | `&lt;b&gt;Bold&lt;/b&gt;` (no double escape) |
| `forceescape` | `{{ x\|safe\|forceescape }}` | `&lt;b&gt;Bold&lt;/b&gt;` |
| `Markup` object | `Markup("<b>ok</b>")` passed from Python | `<b>ok</b>` |
| `striptags` | `{{ x\|striptags }}` | `Bold` |

```python
from markupsafe import Markup
render_template("page.html", x=Markup("<b>ok</b>"))      # <b>ok</b> (marked safe in Python)
Markup("<b>") + "<i>"                                     # <b>&lt;i&gt;  (plain text added is escaped)
```

### 15.1 `autoescape` block

```html
{% autoescape false %}
    {{ x }}        <!-- <b>Bold</b>  (unescaped) -->
{% endautoescape %}

{% autoescape true %}
    {{ x }}        <!-- &lt;b&gt;Bold&lt;/b&gt;  (escaped) -->
{% endautoescape %}
```

- **Blocks nest:** `autoescape true` inside `autoescape false` turns escaping back on for that inner part.

### 15.2 When Flask auto-escapes

| Template | Auto-escape |
|---|---|
| `.html`, `.htm`, `.xml`, `.xhtml`, `.svg` files | **On** |
| `render_template_string(...)` | **On** |
| `.txt`, `.json`, `.md`, `.jinja` and other extensions | **Off** |

- **Edge case:** a `.txt` template renders `<b>Bold</b>` unescaped. Do not use non-HTML extensions for HTML output.

### 15.3 Escaping details

- **Quotes are escaped:** `<a title="{{ x }}">` with `x = '" onmouseover="bad'` gives `<a title="&#34; onmouseover=&#34;bad">`, so quoted attributes are safe.
- **Always quote attributes.** An unquoted `<a title={{ x }}>` can still be broken by a space.
- **Special characters:** `&` becomes `&amp;`, `'` becomes `&#39;`, `"` becomes `&#34;`.
- **String building keeps safety:** `'<i>' ~ safe_value` escapes the plain part and keeps the safe part.
- **`join` escapes each item:** `["<a>", "b"]|join(', ')` gives `&lt;a&gt;, b`.
- **Data into JavaScript:** use `|tojson`, never plain `{{ }}`.

```html
<script>var d = {{ data|tojson }};</script>
<!-- data={"name": "Al</script>", "n": 1} -> var d = {"n": 1, "name": "Al</script>"}; -->
<div data-x='{{ d|tojson }}'></div>
<!-- the ' and < inside the data become ' and <, so the attribute cannot be broken -->
```

---

## 16. Whitespace Control

By default Jinja2 tags leave blank lines and spaces in the HTML. Add `-` to strip whitespace.

**Syntax:**

```html
{%- tag -%}      strips whitespace on both sides
{%- tag %}       strips before only
{% tag -%}       strips after only
{{- expr -}}     works for expressions too
```

```python
render_template_string("a\n{% if true %}\nb\n{% endif %}\nc")
# 'a\n\nb\n\nc'        default: extra blank lines

render_template_string("a\n{%- if true -%}\nb\n{%- endif -%}\nc")
# 'abc'                both sides stripped

render_template_string("a\n{%- if true %}\nb\n{% endif %}\nc")
# 'a\nb\n\nc'          strip before the tag only

render_template_string("{% for i in [1,2,3] %}\n{{ i }}\n{% endfor %}")
# '\n1\n\n2\n\n3\n'

render_template_string("{% for i in [1,2,3] -%}\n{{ i }}\n{%- endfor %}")
# '123'

render_template_string("[ {{- 'x' -}} ]")
# '[x]'
```

### 16.1 Environment-wide options

```python
app.jinja_env.trim_blocks = True      # removes the first newline after a block tag
app.jinja_env.lstrip_blocks = True    # strips spaces/tabs before a block tag at line start
```

```python
# trim_blocks + lstrip_blocks:
"a\n  {% if true %}\nb\n  {% endif %}\nc"   ->  'a\nb\nc'
# neither option:
"a\n  {% if true %}\nb\n  {% endif %}\nc"   ->  'a\n  \nb\n  \nc'
# only trim_blocks:
"{% for i in [1,2] %}\n{{ i }}\n{% endfor %}" -> '1\n2\n'
```

- **`{%+`** disables `lstrip_blocks` for one tag: `"a\n  {%+ if true %}b{% endif %}"` keeps the spaces (`'a\n  b'`).
- **Trailing newline:** a single newline at the very end of a template is removed (`"abc\n"` renders as `abc`).
- **Edge case:** `-` removes **all** adjacent whitespace, including newlines inside `<pre>` blocks and between inline elements. Use carefully.

---

## 17. Raw Blocks and Literal Delimiters

To show Jinja2 syntax as text (documentation, JavaScript frameworks like Vue or Angular), skip processing.

**Syntax:**

```html
{% raw %}
    ... shown as-is, not processed ...
{% endraw %}
```

```html
{% raw %}{{ this will not be treated as a variable }}{% endraw %}
<!-- Output: {{ this will not be treated as a variable }} -->

{% raw %}{% for i in x %}{% endraw %}
<!-- Output: {% for i in x %} -->

{{ '{{' }} x {{ '}}' }}
<!-- Output: {{ x }}  (a single delimiter as a string literal) -->
```

---

## 18. Global Functions

Functions available anywhere in a template, not tied to a variable.

| Function | Purpose | Example | Output |
|---|---|---|---|
| `range(n)` | Number sequence | `{% for i in range(3) %}{{ i }}{% endfor %}` | `012` |
| `range(a, b)` | Start to stop | `range(1, 4)` | `123` |
| `range(a, b, step)` | With step | `range(0, 10, 5)` | `0 5` |
| `range(3, 0, -1)` | Counting down | | `321` |
| `dict(a=1, b=2)` | Dict inline | `{{ dict(a=1, b=2) }}` | {'a': 1, 'b': 2} |
| `lipsum(n)` | Placeholder text | `{{ lipsum(2) }}` | random lorem ipsum, 2 paragraphs |
| `cycler(a, b)` | Rotating values | see below | |
| `joiner(sep)` | Separator after first use | see below | |
| `namespace(...)` | Mutable object | section 10.3 | |

```html
{% for i in range(5) %}{{ i }} {% endfor %}                        <!-- 0 1 2 3 4 -->
{% for i in range(4) %}{{ 'even' if i % 2 == 0 else 'odd' }} {% endfor %}   <!-- even odd even odd -->

{% set c = cycler('odd', 'even') %}
{{ c.next() }} {{ c.next() }} {{ c.next() }} cur={{ c.current }}
<!-- odd even odd cur=even  (current = the value next() will return next) -->

{% set sep = joiner(', ') %}{% for x in ['a','b','c'] %}{{ sep() }}{{ x }}{% endfor %}
<!-- a, b, c -->
```

- **`lipsum(n=5, html=True, min=20, max=100)`:** `lipsum(1)` gives one paragraph, `lipsum(2, false, 3, 6)` gives two plain-text paragraphs of 3 to 6 words.
- **`cycler.reset()`** restarts the cycle. Call it with `{% set _ = c.reset() %}` (the `do` tag needs an extension, section 23).
- **A context variable with the same name shadows a global:** passing `range="custom"` makes `{{ range }}` print `custom`.

---

## 19. Slicing

Lists and strings slice like Python.

**Syntax:** `{{ value[start:stop:step] }}`

```html
{{ [1,2,3,4,5][1:3] }}      <!-- [2, 3] -->
{{ [1,2,3,4,5][:2] }}       <!-- [1, 2] -->
{{ [1,2,3,4,5][-2:] }}      <!-- [4, 5] -->
{{ [1,2,3,4,5][::2] }}      <!-- [1, 3, 5] -->
{{ "Hello World"[0:5] }}    <!-- Hello -->
{{ "Hello"[::-1] }}         <!-- olleH -->
{{ 'abcdef'[::2] }}         <!-- ace -->
{{ items[:2] }}             <!-- first two items of a passed list -->
```

- **Use for:** "top 3" lists (`{% for p in products[:3] %}`).

---

## 20. Flask Template Context

Flask makes several objects available in every template without passing them.

| Name | What it is |
|---|---|
| `request` | The current request |
| `session` | The session dictionary |
| `g` | Per-request storage object |
| `config` | The app configuration |
| `url_for()` | Builds URLs (section 21) |
| `get_flashed_messages()` | One-time flash messages |

```html
{{ request.path }} | {{ request.method }} | {{ request.args.get('q') }}
<!-- /page | GET | flask   (URL: /page?q=flask) -->
{{ request.args.get('zz', 'none') }}          <!-- none -->
{{ session.get('user', 'guest') }}            <!-- Alice (if set) or guest -->
{{ g.user }}                                  <!-- value set on g during the request -->
{{ config.DEBUG }} | {{ config['TESTING'] }}  <!-- False | False -->
```

- **`request`, `session`, `g`, `config`, `url_for`, `get_flashed_messages` are Flask globals,** so they work even inside imported macros without `with context`.
- **Do not print `config` itself** (it contains `SECRET_KEY`). Read single safe keys only.

### 20.1 Flash messages

**Syntax (Python):** `flash(message, category="message")`
**Syntax (template):** `get_flashed_messages(with_categories=False, category_filter=[])`

```python
from flask import flash

flash("Saved!", "success")
flash("Careful", "warning")
```

```html
{% with messages = get_flashed_messages() %}
    {% if messages %}
        <ul>
        {% for msg in messages %}
            <li>{{ msg }}</li>
        {% endfor %}
        </ul>
    {% endif %}
{% endwith %}
<!-- 'messages' is not accessible outside this block -->
```

```html
{% with msgs = get_flashed_messages(with_categories=true) %}
    {% for cat, m in msgs %}[{{ cat }}] {{ m }};{% endfor %}
{% endwith %}
<!-- [success] Saved!;[warning] Careful; -->

{{ get_flashed_messages(category_filter=['warning']) }}   <!-- ['Careful'] -->
```

- **Why `with`:** the `messages` variable stays local, so it does not leak elsewhere in the page.
- **One-time:** flashed messages are removed from the session once they are read, so they do not reappear on the next page.
- **Needs `app.secret_key`:** flash stores messages in the session.
- **Typical categories:** `success`, `info`, `warning`, `danger`, used as CSS class names.

---

## 21. `url_for()` in Templates

**Definition:** `url_for()` builds a URL from a view function's name, so links stay correct when routes change.

**Syntax:**

```html
{{ url_for('function_name') }}
{{ url_for('function_name', param_name=value) }}
{{ url_for('static', filename='path/to/file.ext') }}
```

```python
@app.route("/")
def home(): ...

@app.route("/user/<username>")
def profile(username): ...
```

```html
<head>
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
</head>
<body>
    <nav>
        <a href="{{ url_for('home') }}">Home Page</a>
        <a href="{{ url_for('profile', username='alice') }}">My Profile</a>
    </nav>
</body>
<!-- /static/css/style.css   /   /user/alice -->
```

- **Link stability:** changing `@app.route('/about-us')` to `@app.route('/about')` needs no template edits.
- **Dynamic parameters:** route variables are filled by keyword (`username='alice'`).
- **Extra keywords become a query string:** `url_for('home', page=2)` gives `/?page=2`.
- **Absolute URL:** `url_for('home', _external=True)` gives `http://localhost/` (needed in emails).
- **Static files:** `url_for('static', filename='a.css')` gives `/static/a.css`.
- **Wrong function name:** raises `BuildError`.

---

## 22. Custom Filters, Tests, Globals, Context Processors

### 22.1 Custom filters

**Syntax:**

```python
@app.template_filter('filter_name')
def filter_function(value):
    return modified_value
```

```python
@app.template_filter('reverse_string')
def reverse_string(s):
    return s[::-1]

@app.template_filter()                      # name defaults to the function name
def currency(v, symbol="$"):
    return f"{symbol}{v:,.2f}"

def initials(s):
    return "".join(w[0] for w in s.split()).upper()
app.add_template_filter(initials, "initials")        # registration without a decorator
app.jinja_env.filters["double"] = lambda x: x * 2    # direct registration
```

```html
{{ "hello" | reverse_string }}           <!-- olleh -->
{{ 1234.5 | currency }}                  <!-- $1,234.50 -->
{{ 9 | currency("€") }}                  <!-- €9.00 -->
{{ "john smith" | initials }}            <!-- JS -->
{{ 4 | double }}                         <!-- 8 -->
{{ "hello world" | title | reverse_string }}   <!-- dlroW olleH -->
```

- **The first function argument is the piped value;** extra arguments come from the parentheses.

### 22.2 Custom tests

```python
@app.template_test('prime')
def is_prime(n):
    return n > 1 and all(n % i for i in range(2, int(n ** 0.5) + 1))

app.jinja_env.tests["short"] = lambda s: len(s) < 4
```

```html
{{ 7 is prime }} {{ 8 is prime }}            <!-- True False -->
{{ 'abc' is short }} {{ 'abcdef' is short }} <!-- True False -->
```

### 22.3 Custom global functions and values

```python
@app.template_global('greet')
def greet(name):
    return f"Hello, {name}!"

app.jinja_env.globals["site_year"] = 2026
```

```html
{{ greet("Alice") }}     <!-- Hello, Alice! -->
{{ site_year }}          <!-- 2026 -->
```

### 22.4 Context processors

**Definition:** a context processor injects variables or functions into **every** template automatically, so you do not pass them in each `render_template()` call (site name, current year, logged-in user).

**Syntax:**

```python
@app.context_processor
def inject_variable():
    return dict(variable_name=value)
```

```python
@app.context_processor
def inject_site_name():
    return dict(site_name="My Flask App", shout=lambda s: s.upper() + "!")
```

```html
<footer>{{ site_name }}</footer>     <!-- My Flask App  (available in ALL templates) -->
{{ shout('hi') }}                    <!-- HI! -->
```

- **Return a dict;** values can be functions.
- **Not visible in imported templates without `with context`** (section 12.1).
- **Register before the first request;** adding setup code after the app has handled a request raises an error.

---

## 23. Environment Options and Extensions

The Jinja2 environment is `app.jinja_env`. Change it before the first template is rendered.

| Setting | Effect |
|---|---|
| `app.jinja_env.trim_blocks = True` | Removes the first newline after a block tag |
| `app.jinja_env.lstrip_blocks = True` | Strips leading spaces before a block tag |
| `app.jinja_env.undefined = jinja2.StrictUndefined` | Missing variables raise errors |
| `app.jinja_env.add_extension("jinja2.ext.loopcontrols")` | Enables `break` and `continue` |
| `app.jinja_env.add_extension("jinja2.ext.do")` | Enables `{% do %}` |
| `app.jinja_env.filters[...] / tests[...] / globals[...]` | Register custom pieces |
| `TEMPLATES_AUTO_RELOAD = True` (config) | Reload templates on change (off by default outside debug mode) |

```html
{% set items = [1, 2] %}{% do items.append(3) %}{{ items }}
<!-- With jinja2.ext.do enabled: [1, 2, 3].  Without it: TemplateSyntaxError: Encountered unknown tag 'do' -->
```

- **Default globals already present:** `config`, `cycler`, `dict`, `g`, `get_flashed_messages`, `joiner`, `lipsum`, `namespace`, `range`, `request`, `session`, `url_for`.

---

## 24. Security: XSS and SSTI

### 24.1 XSS

- Keep auto-escaping on (section 15).
- Never apply `| safe` or `{% autoescape false %}` to user input.
- Quote every HTML attribute.
- Use `|tojson` to pass data into JavaScript.

### 24.2 Server-Side Template Injection (SSTI)

**Definition:** SSTI happens when user input becomes part of the **template source** instead of being passed as a **variable**, so the user's text is executed as Jinja2 code.

```python
# UNSAFE: user text is concatenated into the template
render_template_string("Hello " + user_input)      # user_input = "{{ 7*7 }}"
# -> Hello 49          (the expression was evaluated)

# SAFE: user text is passed as data
render_template_string("Hello {{ u }}", u=user_input)
# -> Hello {{ 7*7 }}   (printed as plain text)
```

- **Rule:** the template string must be a fixed string written by you. User data always goes in as a variable.
- **Probe used by testers:** `{{7*7}}` returning `49` shows that input reaches the template engine.
- **Prefer `render_template()` with files** for anything that touches user input.
- **Do not expose `config`** or other internals in templates a user can influence.

---

## 25. Using Jinja2 Without Flask

Jinja2 is a standalone library (`pip install jinja2`).

**Syntax:**

```python
from jinja2 import Template, Environment, DictLoader, select_autoescape
```

```python
Template("Hello {{ name }}!").render(name="Alice")          # 'Hello Alice!'
Template("{{ x }}").render(x="<b>")                         # '<b>'          (NO escaping by default!)
Environment(autoescape=True).from_string("{{ x }}").render(x="<b>")   # '&lt;b&gt;'

env = Environment(
    loader=DictLoader({
        "base": "[{% block b %}{% endblock %}]",
        "page": '{% extends "base" %}{% block b %}hi {{ n }}{% endblock %}',
    }),
    autoescape=select_autoescape(),
)
env.get_template("page").render(n="Alice")                  # '[hi Alice]'
env.from_string("{% for i in range(3) %}{{ i }}{% endfor %}").render()   # '012'
Template("{{ a }}").render({"a": 1})                        # '1'  (a dict also works)
```

- **Autoescape is OFF by default outside Flask.** Turn it on for HTML.
- **Loaders:** `FileSystemLoader("templates")` for files, `DictLoader({...})` for in-memory templates.
- **Use cases:** config files, emails, reports, code generation.

---

## 26. Full Example

**Project layout:**

```
project/
├── app.py
├── static/style.css
└── templates/
    ├── base.html
    ├── navbar.html
    ├── macros.html
    ├── index.html
    └── about.html
```

**`app.py`:**

```python
from flask import Flask, render_template, flash

app = Flask(__name__)
app.secret_key = "dev"

@app.context_processor
def inject():
    return {"site_name": "My Flask App"}

@app.template_filter("currency")
def currency(v, symbol="$"):
    return f"{symbol}{v:,.2f}"

PRODUCTS = [
    {"name": "Pen",  "price": 1.5,    "stock": 10},
    {"name": "Book", "price": 12,     "stock": 0},
    {"name": "Bag",  "price": 1234.5, "stock": 3},
]

@app.route("/")
def index():
    flash("Welcome back!")
    return render_template("index.html", products=PRODUCTS, user="alice")

@app.route("/about")
def about():
    return render_template("about.html")
```

**`templates/base.html`:**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <title>{% block title %}{{ site_name }}{% endblock %}</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    {% include "navbar.html" %}
    {% with messages = get_flashed_messages() %}
        {% if messages %}<ul>{% for m in messages %}<li>{{ m }}</li>{% endfor %}</ul>{% endif %}
    {% endwith %}
    {% block content %}{% endblock %}
    <footer>&copy; {{ site_name }}</footer>
</body>
</html>
```

**`templates/navbar.html`:**

```html
<nav><a href="{{ url_for('index') }}">Home</a> | <a href="{{ url_for('about') }}">About</a></nav>
```

**`templates/macros.html`:**

```html
{% macro product_row(p, n) -%}
<tr class="{{ 'out' if p.stock == 0 else 'in' }}"><td>{{ n }}</td><td>{{ p.name|upper }}</td><td>{{ p.price|currency }}</td></tr>
{%- endmacro %}
```

**`templates/index.html`:**

```html
{% extends "base.html" %}
{% from "macros.html" import product_row %}
{% block title %}Products - {{ super() }}{% endblock %}
{% block content %}
<h1>Hello, {{ user|capitalize }}!</h1>
<table>
{% for p in products %}
    {{ product_row(p, loop.index) }}
{% else %}
    <tr><td>No products.</td></tr>
{% endfor %}
</table>
<p>Total stock: {{ products|sum(attribute="stock") }}</p>
{% endblock %}
```

**Rendered output of `/` (blank lines removed):**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <title>Products - My Flask App</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <nav><a href="/">Home</a> | <a href="/about">About</a></nav>
        <ul><li>Welcome back!</li></ul>
<h1>Hello, Alice!</h1>
<table>
    <tr class="in"><td>1</td><td>PEN</td><td>$1.50</td></tr>
    <tr class="out"><td>2</td><td>BOOK</td><td>$12.00</td></tr>
    <tr class="in"><td>3</td><td>BAG</td><td>$1,234.50</td></tr>
</table>
<p>Total stock: 13</p>
    <footer>&copy; My Flask App</footer>
</body>
</html>
```

- **With an empty product list** the `for-else` branch prints `<tr><td>No products.</td></tr>` and the total shows `0`.
- **This one page uses:** inheritance, `super()`, include, `with`, flash, macro import, `for-else`, `loop.index`, ternary, filters (`upper`, `capitalize`, `sum`, custom `currency`), `url_for`, and a context processor.

---

## 27. Common Errors and Edge Cases

| Problem | Cause | Fix |
|---|---|---|
| `TemplateNotFound: file.html` | File not in `templates/`, or folder misplaced | Create or move the file; path is relative to `templates/` |
| Variable shows blank | Name mismatch, or missing variable | Match `render_template("f.html", x=value)` with `{{ x }}` exactly; use `StrictUndefined` while developing |
| `UndefinedError: 'x' is undefined` | Attribute of an undefined value, or math/`int` on it | Guard with `is defined` or `default` |
| `default('N/A')` does not replace `None` | `default` only handles undefined | Use `default('N/A', true)` |
| `user.email.domain\|default(...)` still fails | `default` cannot rescue chained access | Check `user.email is defined` first, or use `ChainableUndefined` |
| `TemplateSyntaxError: unknown tag 'break'` / `'do'` | Extension not enabled | `add_extension("jinja2.ext.loopcontrols")` / `jinja2.ext.do` |
| `TemplateAssertionError: No filter named 'x'` | Misspelled or unregistered filter | Fix the name or register it |
| `TemplateAssertionError: block 'a' defined twice` | Duplicate block name | Make block names unique |
| `TemplateRuntimeError: Required block not found` | Child skipped a `required` block | Define the block in the child |
| `TypeError: macro 'm' takes not more than 1 argument(s)` | Too many macro arguments | Add parameters or use `varargs` |
| Total stays `0` after a loop | `set` inside a loop does not change outer variables | Use `namespace` |
| Loop variable missing after the loop | Loop variable is loop-local | Use `namespace` or set before the loop |
| Imported macro does not see my variable | Imports have no context by default | Pass an argument, or add `with context` |
| `d.items` prints a method | Dot lookup finds the attribute first | Use `d['items']` |
| HTML shows as text | Auto-escaping is working | Use `\|safe` only for trusted content |
| `.txt` template shows raw `<b>` | No auto-escape for non-HTML extensions | Use `.html`, or `\|e` manually |
| `{{ }}` inside JS breaks | Wrong escaping context | Use `{{ data\|tojson }}` |
| Printed list shows `&#39;` in source | Quotes are escaped in HTML | Normal: the browser displays `'` |
| `0 is false` gives `False` | `is false` tests the exact boolean | Use `{% if not x %}` |
| `round` shows `4.0` | `round` returns a float | Add `\|int` |
| `5 / 2` gives `2.5`, `10 / 5` gives `2.0` | `/` is true division | Use `//` for integers |
| `'a' + 1` fails | `+` does not mix string and number | Use `~` |
| `-` ate needed spaces | Whitespace control strips everything adjacent | Remove the `-` on that tag |
| Template changes not showing | Template cache | Restart, enable debug mode, or set `TEMPLATES_AUTO_RELOAD = True` |
| `render_template_string("Hello " + user)` | SSTI | Pass user data as a variable |
| Secrets in HTML comments | `<!-- {{ x }} -->` is still evaluated and sent | Use `{# #}` for notes |

---

## 28. Cheat Sheet

| Concept | Syntax | Key Point |
|---|---|---|
| Render template | `render_template("p.html", x=value)` | File must be in `templates/` |
| Print variable | `{{ variable }}` | Missing variable prints nothing |
| Statement | `{% ... %}` | Logic: if, for, block, macro |
| Comment | `{# comment #}` | Never reaches the browser (unlike `<!-- -->`) |
| Attribute / item | `{{ user.name }}`, `{{ user['name'] }}` | Dot tries attribute first, bracket tries key first |
| Default value | `{{ x \| default("N/A") }}` | Only for undefined; add `, true` for `None`/empty |
| Undefined types | `app.jinja_env.undefined = StrictUndefined` | Catch typos; also `DebugUndefined`, `ChainableUndefined` |
| Math | `+ - * / // % **` | `/` always gives a float, `//` floor division |
| Compare / logic | `== != > < >= <= and or not` | Chained `1 < 2 < 3` works |
| Membership | `{% if "a" in list %}` / `not in` | Works for lists, strings, dicts |
| String join | `{{ "a" ~ 1 }}` | `~` converts to string; `+` needs same types |
| Literals | `true false none [1,2] {"k":"v"} (1,2)` | Lowercase booleans are idiomatic |
| Ternary | `{{ a if cond else b }}` | No `else` gives empty string |
| If / elif / else | `{% if x %}...{% elif y %}...{% else %}...{% endif %}` | Empty list, `0`, `""`, `None` are false |
| For loop | `{% for i in list %}...{% endfor %}` | Works on lists, dicts, strings, `range()` |
| Loop index | `loop.index`, `loop.index0` | 1-based / 0-based |
| Loop position | `loop.first`, `loop.last`, `loop.length`, `loop.revindex` | Detect ends, avoid trailing commas |
| Loop helpers | `loop.cycle('a','b')`, `loop.changed(x)`, `loop.previtem`, `loop.nextitem` | Zebra rows, grouping |
| Loop over dict | `{% for k, v in d.items() %}` | `d\|dictsort` sorts by key |
| For-else | `{% for x in l %}...{% else %}...{% endfor %}` | `else` runs only when the list is empty |
| Loop filter | `{% for u in users if u.active %}` | `loop.index` counts filtered items |
| Recursive loop | `{% for n in tree recursive %}...{{ loop(n.children) }}` | `loop.depth` shows the level |
| Break / continue | `{% break %}`, `{% continue %}` | Need `jinja2.ext.loopcontrols` |
| Filter | `{{ v \| filter(arg) }}` | Chain left to right |
| String filters | `capitalize title upper lower trim replace truncate center indent wordwrap striptags format urlencode` | `truncate(n, true, "~")` kills words |
| List filters | `length first last join sort reverse unique sum min max list batch slice` | Many return iterators: add `\|list` |
| Number filters | `round int float abs filesizeformat` | `round` returns a float |
| Select / map | `map(attribute=) select reject selectattr rejectattr groupby` | Work on dict items too |
| Dict filters | `dictsort`, `items`, `attr` | `dictsort(by="value")` |
| Filter block | `{% filter upper %}...{% endfilter %}` | Applies a filter to a whole block |
| Test | `{% if x is defined %}` | `is not` negates; `is true` is strict |
| Common tests | `defined none even odd divisibleby string iterable mapping callable in eq gt` | `1 is true` is `False` |
| Set variable | `{% set x = 1 %}` | Block form: `{% set g %}...{% endset %}` |
| Scope | `for`, `with`, `macro` make scopes; `if` does not | A `set` inside a loop does not escape |
| Namespace | `{% set ns = namespace(n=0) %}{% set ns.n = ns.n + 1 %}` | The way to update values in loops |
| With | `{% with a = 1 %}...{% endwith %}` | Variables vanish after `endwith` |
| Macro | `{% macro name(a, b="x") %}...{% endmacro %}` | A function for HTML; call `{{ name(1) }}` |
| Macro extras | `varargs`, `kwargs` | Exist only if used in the body |
| Call block | `{% call m() %}...{% endcall %}` with `caller()` | Pass content into a macro |
| Import macros | `{% import "f.html" as m %}` / `{% from "f.html" import x %}` | Add `with context` to share variables |
| Inheritance | `{% extends "base.html" %}` | Must be the first tag in the child |
| Block | `{% block name %}default{% endblock %}` | Child content replaces the default |
| Super | `{{ super() }}` | Keep the parent's block and add more |
| Self | `{{ self.title() }}` | Reuse a block elsewhere in the page |
| Required / scoped block | `{% block x required %}` / `{% block x scoped %}` | Force override / expose loop variables |
| Include | `{% include "f.html" %}` | Sees current context; `ignore missing`, `without context` |
| Escape | `{{ x }}` auto-escaped; `{{ x \| safe }}` raw | `safe` only for trusted content |
| Escape tools | `e`, `forceescape`, `Markup`, `{% autoescape false %}` | `.html` and string templates escape; `.txt` does not |
| JSON in JS | `{{ data \| tojson }}` | Safe in `<script>` and quoted attributes |
| Whitespace | `{%- tag -%}`, `{{- x -}}` | `trim_blocks`, `lstrip_blocks`, `{%+` |
| Raw | `{% raw %}...{% endraw %}` | Show `{{ }}` as literal text |
| Globals | `range() dict() lipsum() cycler() joiner() namespace()` | `range(3)` is 0, 1, 2 |
| Slicing | `{{ list[1:3] }}`, `{{ "text"[::-1] }}` | Same as Python |
| Flask objects | `request`, `session`, `g`, `config`, `url_for`, `get_flashed_messages` | Available everywhere, even in imported macros |
| Flash | `get_flashed_messages(with_categories=true)` | Shown once; needs `secret_key` |
| url_for | `{{ url_for('func', id=1) }}` | Static: `url_for('static', filename='x.css')` |
| Custom filter | `@app.template_filter('name')` | First argument is the piped value |
| Custom test | `@app.template_test('name')` | Use as `x is name` |
| Custom global | `@app.template_global('name')` | Callable in every template |
| Context processor | `@app.context_processor` returning a dict | Variables in all templates; not in imports without context |
| Environment | `app.jinja_env.trim_blocks = True`, `add_extension(...)` | Change before the first render |
| SSTI | `render_template_string("Hello {{ u }}", u=data)` | Never concatenate user input into the template string |
| Standalone | `Template("Hi {{ n }}").render(n="Alice")` | Autoescape is off by default outside Flask |