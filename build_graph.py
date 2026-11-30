#!/usr/bin/env python3
r"""Build graph.json: the tiles, arrows and proof stories of the theorem map.

All content (definitions D, tiles T, arrows E) is written by hand below. The script
  1. looks up each tile's anchor text in the thesis .tex file to record its line number
     (skipping anything between \iffalse and \fi), and stops if an anchor is missing;
  2. checks that every arrow, step reference and definition key points to something real;
  3. renders every $...$ and $$...$$ to HTML with KaTeX (one call to node for all snippets),
     and stops on any KaTeX error;
  4. places the tiles in columns (a layered layout, see "layout" below);
  5. writes everything to one JSON file.

Usage: python3 build/build_graph.py CHAPTER.tex graph.json
Needs node and the katex package (npm install). Set KATEX to the package path if it is
not in ./node_modules/katex.
"""
import sys, json, subprocess, html, re, tempfile, os
from collections import defaultdict

TEX, OUT = sys.argv[1], sys.argv[2]
raw = open(TEX, encoding="utf-8").read().split("\n")
live, inside = [True] * len(raw), False
for i, l in enumerate(raw):
    if r"\iffalse" in l: inside = True
    live[i] = not inside
    if inside and r"\fi" in l and r"\iffalse" not in l: inside = False
def find(a):
    for i, l in enumerate(raw):
        if live[i] and a in l: return i + 1
    raise SystemExit("anchor not found: " + a)

# ------------------------------------------------------------------ definitions
D = {
 "B": ("Symmetric space B(V)", r"Vectors $Z$ with $(Z,Z)=-1$ on one sheet. For signature $(3,1)$ this is hyperbolic 3-space $\mathcal{H}^{(3)}=\mathbb{C}\times\mathbb{R}_{>0}$."),
 "eta": ("1-form η(τ,X)", r"A smooth 1-form on $B$: $W\mapsto\sqrt{v}\,(X,W)\,e^{\pi i u(X,X)}\,e^{-\pi v(X,X)_Z}$. A Gaussian bump concentrated near the hyperplane $X^{\perp}$."),
 "theta": ("Theta series Θ(τ,h+L)", r"The sum of $\eta(\tau,X)$ over all $X$ in the coset $h+L$."),
 "lattice": ("Lattice L(ℓ,N)", r"$\mathbb{Z}e_1\oplus\mathbb{Z}e_2\oplus N\mathbb{Z}e_3\oplus\mathbb{Z}e_4$ with $Q(e_1)=1$, $Q(e_2)=\ell$, $Q(e_3)=Q(e_4)=0$, $(e_3,e_4)=-1$. Signature $(3,1)$. Splits orthogonally into $\langle e_1,e_2\rangle$ and $\langle e_3,e_4\rangle$."),
 "coset": ("Coset h + L", r"A translate of $L$ by $h$ in the dual lattice. The chapter uses $h=c\,e_3+\tfrac{d}{N}\,e_4$."),
 "iso": ("Isotropic vector / line ℓ_z", r"A nonzero vector of length $0$. Isotropic lines $\ell_z$ correspond to boundary points $z\in\mathbb{P}^1(\mathbb{C})$ of $\mathcal{H}^{(3)}$."),
 "geod": ("Geodesic B(H(s,t))", r"Two isotropic lines $\ell_s,\ell_t$ span a plane $H(s,t)$ of signature $(1,1)$. Its $B$ is a geodesic in $\mathcal{H}^{(3)}$ joining $s$ and $t$; swapping $s$ and $t$ reverses its orientation."),
 "esbasis": ("Isotropic basis e_s, e_t", r"Isotropic generators $e_s,e_t$ of $\ell_s,\ell_t$ with $(e_s,e_t)<0$. Write $X=X_\perp+a\,e_s+b\,e_t$; the pair $(a,b)$ is the part of $X$ inside $H(s,t)$."),
 "sign": ("Positive / negative / isotropic projection", r"The part $a\,e_s+b\,e_t$ of $X$ has positive length if $ab<0$, negative if $ab>0$, and zero length (but nonzero) if exactly one of $a,b$ is $0$."),
 "proper": ("Proper length m", r"A rational $m$ that cannot be written $x^2+\ell y^2$ with $x,y\in\mathbb{Q}$."),
 "rl": ("r_ℓ(k)", r"The number of integer pairs $(x_1,x_2)$ with $x_1^2+\ell x_2^2=k$."),
 "hurwitz": ("Hurwitz zeta ζ(s,a)", r"$\zeta(s,a)=\sum_{k\ge0}(k+a)^{-s}$, continued analytically in $s$."),
 "theta0": ("Zeta term Θ₀", r"The extra constant in some Fourier coefficients: $\zeta\!\left(1-\tfrac cN,0\right)-\zeta\!\left(\tfrac cN,0\right)$, coming from the isotropic $x_4=0$ vectors."),
 "delta": ("Δ_{X,∞}{s,t}", r"The normalized integral of $\eta(\tau,X)$ over $B(H(s,t))$. Geometrically a signed count of how the geodesic crosses the hyperplane $B(X^{\perp})$; values $0,\pm\tfrac12,\pm1$."),
 "msym": ("Modular symbol", r"A function $m(s,t)$ on pairs of boundary points with $m(s,t)+m(t,s)=0$ and $m(r,s)+m(s,t)+m(t,r)=0$. Like integrating a closed form along paths between cusps."),
 "invsym": ("Γ-invariant modular symbol", r"$m(\gamma s,\gamma t)\mid\gamma=m(s,t)$ for all $\gamma\in\Gamma$. For $\mathbb{Z}$-valued symbols the action on $\mathbb{Z}$ is trivial."),
 "gamma": ("Γ₁ᴷ(N)", r"Matrices $\begin{pmatrix}x&y\\z&w\end{pmatrix}$ in $\mathrm{SL}_2(\mathbb{Z}[\sqrt{-\ell}])$ with $N\mid z$ and $x\equiv w\equiv1\pmod N$."),
 "Z": ("Z(m,h+L){s,t}", r"$\sum\Delta_{v,\infty}\{s,t\}$ over $v\in h+L$ with $Q(v)=m$. For proper $m$ it is the $m$-th Fourier coefficient of the integrated theta series."),
 "cocycle": ("1-cocycle", r"$\Phi:\Gamma\to M$ with $\Phi(\gamma_1\gamma_2)=\Phi(\gamma_1)+\gamma_1\cdot\Phi(\gamma_2)$."),
 "action": ("SL₂(K)-action on V", r"$\gamma$ acts by $X\mapsto\gamma X\bar\gamma^{-1}$ (matrix model). It preserves the quadratic form, so it acts by isometries on $V$ and on $\mathcal{H}^{(3)}$."),
}

# ------------------------------------------------------------------ tiles
T = []
def tile(id, label, kind, sec, anchor, plain, tech, defs, steps, checks=(), cited=False, ext=False):
    T.append(dict(id=id, label=label, kind=kind, sec=sec, line=find(anchor) if anchor else 0,
                  plain=plain, tech=tech, defs=list(defs), steps=steps, checks=list(checks), cited=cited, ext=ext))
S = lambda plain, tech, uses=(): dict(plain=plain, tech=tech, uses=list(uses))

tile("thetaMod", "Theorem: Θ is a modular form", "thm", "1", "Let $D_{\\latticeoverz}$ be the finite module",
 "Adding up the bump-forms over a lattice coset gives something that transforms in a controlled way when τ moves by the modular group.",
 r"$\Theta(\tau,h+L)=\sum_{X\in h+L}\eta(\tau,X)$ is real-analytic in $\tau$, $1$-form valued on $B$, and transforms as a vector-valued modular form of weight $n/2$ and type $\rho_L$ (the Weil representation).",
 ["B","eta","theta","lattice","coset"],
 [S("Not proved in the chapter.", "The statement is quoted from Funke–Millson (2001). It is why integrating Θ over a cycle can give a modular form, which the later theorems exploit.")],
 cited=True)

tile("P23", "Prop 2.3: positive length gives ±1", "prop", "1", "[Proposition 2.3",
 "In a 2-dimensional (1,1) space, if X leans the 'positive' way the integral of η along the entire geodesic is exactly +1 or −1 (times a phase), never anything in between.",
 r"For $X=x_1f_1+x_2f_2$ with $x_1x_2<0$: $e^{-2\pi i x_1x_2}\displaystyle\int_{B(H)}\eta(\tau,X)=+1$ if $x_2>0$ and $-1$ if $x_2<0$. (Kudla 1981, Prop 2.3.)",
 ["geod","iso","eta","sign"],
 [S(r"Walk along the curve with a single parameter $t$.", r"$B(H)=\{t f_1+f_2/t:\ t>0\}$; take $Z_t=\tfrac1{\sqrt2}\,(f_1/t+t f_2)$ and tangent $W_t=\tfrac1{\sqrt2}\,(-f_1/t+t f_2)$."),
  S("Write the integrand explicitly.", r"Pulling back gives $\sqrt{v}\,(-x_1t+x_2/t)\,\exp\!\big(-\pi v(x_1t+x_2/t)^2\big)\,\tfrac{dt}{t}$, times a constant phase factor."),
  S(r"Change variable to $f=x_1t+x_2/t$.", r"$df=(x_1t-x_2/t)\,\tfrac{dt}{t}$, so the integrand becomes $-\sqrt{v}\,e^{-\pi v f^2}\,df$. For $x_1x_2<0$, $f$ runs over the whole real line."),
  S("Recognize a Gaussian.", r"$\int_{\mathbb{R}}\sqrt{v}\,e^{-\pi v f^2}\,df=1$, so the integral is $-1$ when $x_1>0>x_2$, and $+1$ in the opposite case.")])

tile("P24", "Prop 2.4: negative length gives 0", "prop", "1", "[Proposition 2.4",
 "If X leans the 'negative' way, the contributions from the two halves of the geodesic cancel exactly.",
 r"For $X=x_1f_1+x_2f_2$ with $x_1x_2>0$: $e^{-2\pi i x_1x_2}\displaystyle\int_{B(H)}\eta(\tau,X)=0$. (Kudla 1981, Prop 2.4.)",
 ["geod","eta","sign"],
 [S("Use the same parametrization and integrand as in Prop 2.3.", r"Integrand: $\sqrt{v}\,(-x_1t+x_2/t)\exp\!\big(-\pi v(x_1t+x_2/t)^2\big)\,\tfrac{dt}{t}$."),
  S("Flip the curve onto itself.", r"Substitute $T=x_2/(x_1t)$; then $dT=-T\,\tfrac{dt}{t}$."),
  S("Observe the sign flip.", r"The substitution turns the integral into its own negative, so it equals $0$.")])

tile("P25", "Prop 2.5: isotropic gives ±½", "prop", "1", "[Proposition 2.5",
 "If X lies exactly along one of the two boundary directions, only half the Gaussian is traversed, giving ±½.",
 r"For $X=x_1f_1+x_2f_2$ with $x_1x_2=0$: the normalized integral is $\tfrac12\operatorname{sgn}(x_2)$ if $x_1=0$ and $-\tfrac12\operatorname{sgn}(x_1)$ if $x_2=0$. (Kudla 1981, Prop 2.5.)",
 ["geod","iso","eta","sign"],
 [S("Same parametrization.", r"With $x_1=0$ the integrand is $\sqrt{v}\,(x_2/t)\exp\!\big(-\pi v(x_2/t)^2\big)\,\tfrac{dt}{t}$."),
  S(r"Substitute $f=x_2/t$.", r"The range of $f$ is $(0,\operatorname{sgn}(x_2)\infty)$, one half-line, instead of all of $\mathbb{R}$."),
  S("Half a Gaussian.", r"The integral equals $\operatorname{sgn}(x_2)\int_0^\infty\sqrt{v}\,e^{-\pi v f^2}\,df=\tfrac12\operatorname{sgn}(x_2)$. The case $x_2=0$ is the mirror image.")])

tile("factor", "Θ factors along H(0,∞)", "impl", "2", "We first parametrize the path",
 "Because the lattice splits into two perpendicular pieces, the big theta series splits into a product. Only the hyperbolic piece depends on where you are on the curve, so only that piece needs integrating.",
 r"Along $Z_t=\tfrac1{\sqrt2}\,(e_3/t+t\,e_4)$, $$\sum_{X\in h+L}\eta(\tau,X)(W_t)=\sqrt{2v}\Big(\sum_{x_1,x_2\in\mathbb{Z}}q^{x_1^2+\ell x_2^2}\Big)\Big(\sum_{\substack{x_3\in c+N\mathbb{Z}\\ x_4\in d/N+\mathbb{Z}}}\Big(x_4t-\frac{x_3}{t}\Big)e^{-\pi v(x_4t+x_3/t)^2}\,q^{x_3x_4}\Big).$$ An implicit lemma (the equation labelled 'Theta function ready for integration').",
 ["lattice","coset","eta","theta"],
 [S("Parametrize the curve and pick a tangent.", r"$Z_t$ and $W_t$ above both lie in $\mathbb{R}e_3+\mathbb{R}e_4$."),
  S("Split each vector in L along the orthogonal decomposition.", r"$V=(\mathbb{R}e_1+\mathbb{R}e_2)\oplus(\mathbb{R}e_3+\mathbb{R}e_4)$; $X=D_X+H_X$, and $(X,Z_t)$, $(X,W_t)$ only see $H_X$."),
  S("Factor the exponential.", r"The weight splits as $q^{Q(D_X)}\times(\text{a function of }H_X\text{ and }t)\times q^{Q(H_X)}$."),
  S("Sum over the coset.", r"$x_1,x_2\in\mathbb{Z}$ and $(x_3,x_4)\in(c+N\mathbb{Z})\times(d/N+\mathbb{Z})$ vary independently, so the sum becomes a product.")],
 checks=[r"The weight $q^{x_3x_4}$ here, versus $Q(x_3e_3+x_4e_4)=-x_3x_4$ from the Gram matrix. The sign convention is worth a second look against Props 2.3 and 2.4, which are nonzero for $x_1x_2<0$.",
         r"Line 248 has $x_2e_3$ where $x_2e_2$ is meant."])

tile("Fr", "F(r): Hurwitz-zeta continuation", "impl", "2", r"\subsubsection{Computation of $F(r)$}",
 r"The leftover piece (vectors with $x_4=0$) cannot be integrated term by term. Multiply by $t^r$ to make it converge, compute it, then let $r\to0$. The answer is a Gamma factor times a difference of Hurwitz zeta values.",
 r"$$F(r)=\int_0^\infty\sum_{x_3\in c+N\mathbb{Z}}\Big(-\frac{x_3}{t}\Big)e^{-\pi v(x_3/t)^2}\,t^{r}\,\frac{dt}{t}=-\tfrac12(\pi v)^{\frac{r-1}{2}}\,\Gamma\!\Big(\tfrac{1-r}{2}\Big)N^{r}\Big[\zeta\!\Big(\tfrac cN,-r\Big)-\zeta\!\Big(1-\tfrac cN,-r\Big)\Big],$$ holomorphic at $r=0$, with $F(0)=\dfrac{1}{2\sqrt v}\Big(\zeta\!\big(1-\tfrac cN,0\big)-\zeta\!\big(\tfrac cN,0\big)\Big)$.",
 ["hurwitz","coset"],
 [S("Integrate one term.", r"Substitute $f=\pi v\,x_3^2/t^2$: $I(x_3)(r)=-\tfrac12\operatorname{sgn}(x_3)\,(\pi v)^{\frac{r-1}{2}}\,|x_3|^{r}\,\Gamma\!\big(\tfrac{1-r}{2}\big)$."),
  S(r"Add up over $x_3\in c+N\mathbb{Z}$.", r"$\sum\operatorname{sgn}(x_3)|x_3|^{r}=\sum_{k\ge0}(c+Nk)^{r}-\sum_{k\ge0}(N-c+Nk)^{r}=N^{r}\Big(\zeta\!\big(\tfrac cN,-r\big)-\zeta\!\big(1-\tfrac cN,-r\big)\Big)$."),
  S(r"Continue to $r=0$.", r"The right side is holomorphic at $r=0$, and $\Gamma(\tfrac12)=\sqrt\pi$ gives $F(0)$.")],
 checks=[r"Convergence region. The term-by-term integral needs $\operatorname{Re}r<1$, and the sum over $x_3$ is a Hurwitz zeta $\zeta(\cdot,-r)$, which converges for $\operatorname{Re}(-r)>1$, i.e. $\operatorname{Re}r<-1$. The text says 'large enough $\operatorname{Re}(r)$'; 'sufficiently negative' looks like what is meant.",
         r"Line 347: the exponent in $I(x_3)(r)$ is missing its minus sign.",
         r"Remark (not in the chapter): $\zeta(0,a)=\tfrac12-a$, so the zeta term is the explicit rational number $\tfrac{2c}{N}-1$, up to the normalization factor."])

tile("fourier", "Theorem: Fourier expansion along H(0,∞)", "thm", "2", "define $r_{\\ell}(k)",
 r"Integrate the theta series along the geodesic from $0$ to $\infty$. The result is a $q$-expansion whose $m$-th coefficient is a signed count of lattice vectors of the right length. For one family of cosets ($d=0$) there is also an extra zeta-value term.",
 r"(1) If $c,d\ne0$: $$\int_0^\infty\Theta\,\frac{dt}{t}=\sum_{m}\Big(\sum_{k=0}^{\lfloor m\rfloor}r_\ell(k)\sum_{x_3x_4=m-k}\operatorname{sgn}(x_3)\Big)q^m.$$ (2) If $d=0$ and $(c,N)=1$: the same sum with $x_4\ne0$, plus a term $\Theta_0=\zeta\!\big(1-\tfrac cN,0\big)-\zeta\!\big(\tfrac cN,0\big)$.",
 ["theta","lattice","coset","rl","theta0","hurwitz"],
 [S("Reduce to one variable.", r"By the factorization, only the $(x_3,x_4)$-part depends on $t$; the $(x_1,x_2)$-part is a constant theta series.", ["factor"]),
  S(r"Case $c,d\ne0$: swap the integral and the sum.", r"Justified by Kudla 1981, Prop 2.1. Every term has $x_3x_4\ne0$.", ["kudla81"]),
  S("Evaluate each term.", r"A term is a $(1,1)$-integral: it contributes $\pm q^{\cdots}$ when the projection is positive, and $0$ when negative. Collecting by exponent gives the sign sums.", ["P23","P24"]),
  S(r"Case $d=0$: the $x_4=0$ vectors are isotropic.", r"Each such term would contribute $\pm\tfrac12$, but there are infinitely many, and the sum and integral cannot be swapped.", ["P25","kudla82"]),
  S(r"Split off $x_4=0$ and regularize.", r"The $x_4\ne0$ part is handled as in the first case. The $x_4=0$ part is evaluated through $t^{r}$ and continued to $r=0$.", ["Fr"]),
  S("Assemble.", r"The $m$-th coefficient is the sign sum, plus $\Theta_0$ in the $d=0$ case.")],
 checks=[r"Part 2 as stated has $\Theta_0$ in front of every coefficient, but the general formula (general $m$-th coefficient) has $r_\ell(m)\,\Theta_0$. The factor $r_\ell(m)$ seems to be missing from the theorem statement.",
         r"$\Theta_0$ is defined as $\sqrt{2v}\,F(0)=\tfrac1{\sqrt2}\big(\zeta(1-\tfrac cN,0)-\zeta(\tfrac cN,0)\big)$; the statement drops the $1/\sqrt2$.",
         r"Exponent and range: $q^{x_3x_4}$ with $x_3x_4=m-k\ge0$ would, by Prop 2.4, give $0$. The sign convention ($Q=-x_3x_4$) needs the same second look as in the factorization."])

tile("v2", "Sign formula along any geodesic H(s,s′)", "impl", "2", r"\subsection{Integration along General Geodesic}",
 "The same three cases as Props 2.3–2.5, but for any pair of boundary points, expressed through the pairings of X with the isotropic vectors e_s and e_s′.",
 r"With $(e_s,e_{s'})<0$ and $\{e_s,e_{s'}\}$ an oriented basis, $q^{-(X,X)}\displaystyle\int_{B(H(s,s'))}\eta(\tau,X)$ equals $-\operatorname{sgn}(X,e_{s'})$ if $(X,e_s)(X,e_{s'})<0$; $-\tfrac12\operatorname{sgn}(X,e_{s'})$ if $(X,e_s)=0$; $\tfrac12\operatorname{sgn}(X,e_s)$ if $(X,e_{s'})=0$; and $0$ if the product is $>0$.",
 ["geod","esbasis","sign","delta"],
 [S("Reduce to the (1,1) plane.", r"Only the component $a\,e_s+b\,e_{s'}$ of $X$ inside $H(s,s')$ matters for the integral; the perpendicular part just contributes a constant factor."),
  S("Apply the three propositions.", r"Case $ab<0$ uses Prop 2.3, $ab>0$ uses Prop 2.4, and $ab=0$ uses Prop 2.5, with $e_s,e_{s'}$ playing the roles of $f_1,f_2$.", ["P23","P24","P25"]),
  S("Translate to pairings.", r"Since $(X,e_s)=b\,(e_s,e_{s'})$ and $(X,e_{s'})=a\,(e_s,e_{s'})$ with $(e_s,e_{s'})<0$, the signs of $a,b$ become (minus) the signs of the pairings.")],
 checks=["The chapter states this formula directly and does not write out a separate proof."])

tile("genexpr", "General m-th Fourier coefficient", "impl", "2", r"\label{General Expression for Fourier Coefficients}",
 "The same Fourier expansion, but integrated along any geodesic H(s,t) instead of just H(0,∞). It has the same two kinds of terms: signs, and zeta terms.",
 r"For $h=c\,e_3$ with $(c,N)=1$, the $m$-th coefficient is $$\sum_i\Big[\sum_{k=0}^{m-1}\ \sum_{\substack{X_1\in h_i'+L'\\ Q(X_1)=k}}\ \sum_{X_2\in h_i''+L''}-\operatorname{sgn}(X,e_s)\;+\sum_{\substack{X_1\in h_i'+L'\\ Q(X_1)=m}}\Theta_0(h_i''+L'')\Big],$$ where $L'=L\cap H(s,t)^{\perp}$ and $L''=L\cap H(s,t)$.",
 ["lattice","coset","esbasis","geod","theta0","rl"],
 [S("Split the lattice along the plane H(s,t).", r"$L'=L\cap H^{\perp}$, $L''=L\cap H$; the coset $h+L$ is a finite union of products $(h_i'+L')+(h_i''+L'')$."),
  S("Factor Θ as before.", r"$\Theta(h+L)=\sum_i\Theta(h_i'+L')\,\Theta(h_i''+L'')$, exactly as for $H(0,\infty)$.", ["fourier"]),
  S("Integrate the H(s,t) factor.", "Non-isotropic terms integrate term by term using the sign formula; the isotropic part needs the zeta regularization.", ["v2"]),
  S(r"Read off $q^m$.", r"Vectors with $Q(X_1)=k<m$ give sign terms. Vectors with $Q(X_1)=m$ give $\Theta_0$ terms. The explicit value of $\Theta_0$ is not needed later.")],
 checks=[r"Only the case $h=c\,e_3$ with $c$ coprime to $N$ is treated; that choice makes all lengths integers."])

tile("lemmaProper", "Lemma: proper length kills the zeta term", "lemma", "2", r"Let $m$ be a rational such that it is never",
 r"If $m$ is not a sum $x^2+\ell y^2$ over the rationals, then no vector perpendicular to any plane $H(s,t)$ can have length $m$. So the zeta term disappears from the $m$-th coefficient.",
 r"If $m\in\mathbb{Q}$ is never $x^2+\ell y^2$ ($x,y\in\mathbb{Q}$), then for every pair $s,t$ no $X_1\in(\mathbb{Q}e_s\oplus\mathbb{Q}e_t)^{\perp}$ has $Q(X_1)=m$.",
 ["proper","iso","action","lattice"],
 [S(r"Check the base case $H(0,\infty)$.", r"$X_1\perp e_3,e_4$ forces $X_1\in\mathbb{Q}e_1\oplus\mathbb{Q}e_2$, so $Q(X_1)=x^2+\ell y^2$."),
  S("Move a general plane to the base one.", r"Pick $\gamma\in\mathrm{SL}_2(K)$ with $\gamma e_4=e_t$. $\mathrm{SL}_2(K)$ acts by isometries, so $\gamma^{-1}X_1\perp e_4$.", ["egm"]),
  S("Compute the length.", r"$\gamma^{-1}X_1=Y+z\,e_4$ with $Y\in\mathbb{Q}e_1\oplus\mathbb{Q}e_2$, and $Q(Y+z\,e_4)=Q(Y)=x^2+\ell y^2$, since $e_4$ is isotropic and $\perp e_1,e_2$."),
  S("Conclude.", r"$Q$ is preserved by $\gamma$, so $Q(X_1)=x^2+\ell y^2\ne m$. The $\Theta_0$ term in the general coefficient needs such an $X_1$, so it vanishes.", ["genexpr"])],
 checks=[r"Line 432: $(\gamma^{-1}X_1,e_4)=0$ kills the $e_3$-component, leaving $Y+z\,e_4$ (the text writes $Y+z\,e_3$). The conclusion $Q=Q(Y)$ is unaffected."])

tile("propHM", "Prop: infinitely many proper lengths", "prop", "2", "There are infintely many integers that are not of the form",
 r"Numbers that are not $x^2+\ell y^2$ over the rationals exist in abundance, so the lemma above is not vacuous.",
 r"There are infinitely many integers $m$ that are not $x^2+\ell y^2$ for any $x,y\in\mathbb{Q}$. Proof by Hasse–Minkowski and Hilbert symbols.",
 ["proper"],
 [S("Local-global principle.", r"$m$ is represented by $x^2+\ell y^2$ over $\mathbb{Q}$ iff it is over $\mathbb{R}$ and over every $\mathbb{Q}_q$.", ["serre"]),
  S("Real place is fine.", r"For $m\ge0$ there is no obstruction at $\mathbb{R}$. So any failure must happen at a prime."),
  S(r"Hilbert-symbol criterion at $q$.", r"Over $\mathbb{Q}_q$ the form represents $m$ iff $(m,-\ell)_q=(1,\ell)_q$; and $(1,\ell)_q=1$ because $z_1^2-z_2^2=\ell z_3^2$ has the solution $(\alpha,\alpha,0)$.", ["serre"]),
  S("Choose the prime and the number.", r"Take $q>2$ with $\big(\tfrac{-\ell}{q}\big)=-1$ and $m=q^{\beta}$ with $\beta$ odd. Then $(m,-\ell)_q=\big(\tfrac{-\ell}{q}\big)^{\beta}=-1$, so $m$ is not represented.", ["serre"]),
  S("Count.", r"Every odd $\beta$ gives a different $m$, hence infinitely many.")])

tile("lemIso", "Lemma: isotropic vectors with (e_s,e_t) < 0", "lemma", "3", "There exists a collection of isotropic vectors",
 "One can choose a representative isotropic vector for every boundary point so that any two of them have a negative pairing. This fixes all signs consistently for the 3-term relation.",
 r"There are isotropic vectors $e_\alpha$ ($\alpha\in\mathbb{P}^1(K)$) with $(e_s,e_t)<0$ for all $s\ne t$.",
 ["iso","esbasis"],
 [S("Fix a hyperbolic pair.", r"Choose $e_0,e_\infty$ with $(e_0,e_\infty)=-1$."),
  S("Write down candidates.", r"$e_s=v_s+e_0+\tfrac12(v_s,v_s)\,e_\infty$, where $v_s$ lies in the positive-definite complement of $\langle e_0,e_\infty\rangle$."),
  S("Compute pairings.", r"$(e_s,e_t)=-\tfrac12\,(v_s-v_t,\ v_s-v_t)<0$ for $v_s\ne v_t$.")],
 checks=[r"The chapter says $v_s,v_t$ are orthogonal to 'the space generated by $e_s,e_t$'; the complement of $\langle e_0,e_\infty\rangle$ seems to be meant.",
         r"The point $\infty$ needs its own choice: $e_\infty$ itself, with $(e_\infty,e_s)=-1<0$."])

tile("prop23t", "Prop: 2-term, 3-term, equivariance of Δ", "prop", "3", r"\label{2-term and 3-term relations-final}",
 "The signed-intersection count Δ behaves like integrating a closed form along paths: reversing a path flips the sign, going around a triangle adds to zero, and moving everything by a group element changes nothing.",
 r"(1) $\Delta_{X,\infty}\{s,t\}+\Delta_{X,\infty}\{t,s\}=0$. (2) $\Delta_{X,\infty}\{r,s\}+\Delta_{X,\infty}\{s,t\}+\Delta_{X,\infty}\{t,r\}=0$. (3) $\Delta_{\gamma X,\infty}\{\gamma s,\gamma t\}=\Delta_{X,\infty}\{s,t\}$ for all $\gamma\in\mathrm{SL}_2(K)$.",
 ["delta","msym","esbasis","geod","action"],
 [S("Antisymmetry (1).", r"Swapping $s$ and $t$ reverses the orientation of $B(H(s,t))$, which flips the sign of the integral."),
  S("Equivariance (3).", r"Change of variables: $\mathrm{SL}_2(K)$ acts by isometries on $V$ and on $\mathcal{H}^{(3)}$.", ["egm"]),
  S("Set up the 3-term relation (2).", r"Fix all $e_s$ with negative pairings and rewrite $\Delta$ in the explicit variables $(a,b)$ of $X=X_\perp+a\,e_s+b\,e_t$.", ["lemIso","v2"]),
  S(r"Case I: all pairings $(X,e_r),(X,e_s),(X,e_t)$ are nonzero.", "The three coordinate products have a negative triple product, so either all are positive (all Δ = 0) or exactly one is positive, and then the two nonzero signs cancel."),
  S("Cases II–IV: some pairings vanish.", r"$\pm\tfrac12$ terms from isotropic projections cancel in pairs, or all three terms are $0$."),
  S("Geometric reading.", r"$\Delta$ counts crossings of a triangle of geodesics with a hyperplane $B(X^{\perp})$; a closed triangle has zero net crossing. The chapter presents this picture informally.")],
 checks=["Line 862 onward: the pairing bookkeeping is easy to mis-sign; a computer algebra check of Cases I–III is a cheap way to be sure."])

tile("thmInv", "Theorem: invariant integer modular symbol Z", "thm", "3", r"\label{The group acts trivially on coset}",
 r"The chapter's punchline: for proper lengths $m$, the Fourier coefficients assemble into an integer-valued modular symbol that is unchanged by the group $\Gamma_1^K(N)$. That is the raw material for building cocycles.",
 r"$\Gamma_1^K(N)$ preserves $L(\ell,N)$ and each coset in its dual. Hence $Z(m,h+L)\{\cdot,\cdot\}$ is a $\mathbb{Z}$-valued $\Gamma_1^K(N)$-invariant modular symbol (trivial action on $\mathbb{Z}$).",
 ["Z","gamma","lattice","coset","invsym","action","proper"],
 [S("Z is a modular symbol.", r"It is a sum of $\Delta_{v,\infty}\{s,t\}$, and $\Delta$ satisfies the 2- and 3-term relations term by term.", ["prop23t"]),
  S("Z is integer valued.", r"A $\pm\tfrac12$ would require a vector whose projection to $H(s,t)$ is isotropic; for proper $m$ that cannot happen.", ["lemmaProper"]),
  S("The group preserves the lattice.", r"In the matrix model, $\gamma e_i\bar\gamma^{-1}\in L$ for $i=1,\dots,4$ whenever $\gamma\in\Gamma_1^K(N)$."),
  S("The group fixes every coset.", r"Multiply out $\begin{pmatrix}x&y\\z&w\end{pmatrix}\begin{pmatrix}0&d/N\\c&0\end{pmatrix}\begin{pmatrix}\bar w&-\bar y\\-\bar z&\bar x\end{pmatrix}$; using $N\mid z$ and $x\equiv w\equiv1\pmod N$, each entry lands in the same coset of $L$."),
  S("Invariance follows.", r"Re-index the sum over $v$ by $\gamma v$; by equivariance (3) the summands match, giving $Z\{\gamma s,\gamma t\}\mid\gamma=Z\{s,t\}$.", ["prop23t"])],
 checks=[r"Lines 798–801: stray $w\bar m$ and $\mathbb{Z}[1/p]$ appear to be leftovers from an earlier version of the argument."])

tile("cocyc", "Modular symbol ⇒ 1-cocycle", "impl", "3", "Modular symbols invariant under $\\Gamma$ give rise to cocycles",
 r"Given an invariant modular symbol, 'start at $\infty$ and go to $\gamma\infty$' defines a cocycle for the group. This is how the symbols are turned into cocycles in the next chapter.",
 r"If $m\in\mathrm{MS}(\Gamma,\Omega)$, then $\Phi_m(\gamma):=m(\infty,\gamma\infty)$ lies in $Z^1(\Gamma,\Omega)$, where $\gamma$ acts on $\Omega$ by $\gamma\odot\omega=\omega\mid\gamma^{-1}$.",
 ["msym","invsym","cocycle","action"],
 [S(r"Split the path at $\gamma_1\infty$.", r"$\Phi(\gamma_1\gamma_2)=m(\infty,\gamma_1\gamma_2\infty)=m(\infty,\gamma_1\infty)+m(\gamma_1\infty,\gamma_1\gamma_2\infty)$, by the 3-term relation."),
  S("Use invariance on the second piece.", r"$m(\gamma_1\infty,\gamma_1\gamma_2\infty)=m(\infty,\gamma_2\infty)\mid\gamma_1^{-1}$, so the total is $\Phi(\gamma_1)+\gamma_1\odot\Phi(\gamma_2)$.")])

tile("egm", "PSL₂(ℂ) ≅ SO(3,1)⁺ (EGM)", "ext", "ext", None,
 "Bianchi groups, which sit inside SL₂(ℂ), act as isometries of the (3,1) quadratic space and of hyperbolic 3-space.",
 "Elstrodt–Grunewald–Mennicke, §1.3, Prop 3.8–3.12.", ["action"], [], ext=True)
tile("serre", "Hasse–Minkowski & Hilbert symbols (Serre)", "ext", "ext", None,
 "A number is a value of a quadratic form over ℚ exactly when it is over every completion; Hilbert symbols decide the local question.",
 "Serre, A Course in Arithmetic, Ch. III: Thm 8 (local–global), Thm 6 cor. (representability via Hilbert symbols), Thm 1 (symbol at an odd prime).", [], [], ext=True)
tile("kudla81", "Kudla ’81, Prop 2.1: term-by-term integration", "ext", "ext", None,
 "When no term of the sum is isotropic, one may integrate the theta series term by term.",
 "Kudla 1981, Prop 2.1; the (1,1) calculations in Props 2.3–2.5 are from the same paper.", [], [], ext=True)
tile("kudla82", "Kudla ’82: the x₄ = 0 part is not term-by-term", "ext", "ext", None,
 "The isotropic part of the sum cannot be integrated term by term; it must be handled by regularization, and it produces Hurwitz zeta values.",
 "Kudla 1982, Introduction (pp. 2–3).", [], [], ext=True)
byid = {t["id"]: t for t in T}

# ------------------------------------------------------------------ edges
U, C, M = "uses", "cites", "motivates"
E = [
 ("P23","fourier",U,"gives ±q^… for terms with the right sign"),("P24","fourier",U,"gives 0 for terms with the wrong sign"),
 ("P25","fourier",U,"explains why the isotropic x₄=0 terms are special"),("factor","fourier",U,"reduces to a one-variable integral"),
 ("Fr","fourier",U,"evaluates the x₄=0 part"),("kudla81","fourier",C,"term-by-term integration"),
 ("kudla82","fourier",C,"why x₄=0 cannot be done term by term"),("thetaMod","fourier",M,"integrating a modular object gives a modular form"),
 ("P23","v2",U,"positive case"),("P24","v2",U,"negative case"),("P25","v2",U,"isotropic case"),
 ("fourier","genexpr",U,"same method, same shape of answer"),("v2","genexpr",U,"sign terms along a general geodesic"),
 ("genexpr","lemmaProper",U,"the zeta term needs a vector of length m"),("egm","lemmaProper",C,"SL₂(K) acts by isometries"),
 ("egm","prop23t",C,"equivariance"),("lemmaProper","propHM",M,"shows the hypothesis can be met"),
 ("serre","propHM",C,"local–global and Hilbert symbols"),("v2","prop23t",U,"explicit formula for Δ"),
 ("lemIso","prop23t",U,"consistent signs for the 3-term relation"),("prop23t","thmInv",U,"Z is a modular symbol; equivariance"),
 ("lemmaProper","thmInv",U,"proper m ⇒ integer values"),("genexpr","thmInv",M,"Z is the m-th Fourier coefficient"),
 ("cocyc","thmInv",M,"cocycles are the reason invariance is wanted"),
]
for s, t, _, _ in E: assert s in byid and t in byid, (s, t)
edges = [dict(s=s, t=t, type=ty, why=w) for s, t, ty, w in E]
# The column layout below assumes the arrows have no cycles.
from graphlib import TopologicalSorter, CycleError
try:
    tuple(TopologicalSorter({i: [e["s"] for e in edges if e["t"] == i] for i in byid}).static_order())
except CycleError as err:
    raise SystemExit("dependency cycle: " + " -> ".join(err.args[1]))
for t in T:
    for st in t["steps"]:
        for u in st["uses"]: assert u in byid, u
    for d in t["defs"]: assert d in D, d

# ------------------------------------------------------------------ LaTeX -> HTML (KaTeX)
MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)
snips = []
def collect(s):
    for m in MATH.finditer(s):
        snips.append((m.group(1) is not None, (m.group(1) if m.group(1) is not None else m.group(2))))
rich_fields = []
def each_rich():
    for t in T:
        yield t, "plain"; yield t, "tech"
        for st in t["steps"]: yield st, "plain"; yield st, "tech"
        for i in range(len(t["checks"])): yield (t["checks"], i), None
    for k in D: yield (D, k), "gloss"
def getv(o, k):
    if k is None: return o[0][o[1]]
    if isinstance(o, tuple): return o[0][o[1]][1]
    return o[k]
for o, k in each_rich(): collect(getv(o, k))
fd, tmp = tempfile.mkstemp(suffix=".json")
with os.fdopen(fd, "w") as f: json.dump(snips, f)
node = r"""
const katex=require(process.argv[2]);const fs=require('fs');
const sn=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));let bad=[];
const out=sn.map(([d,t],i)=>{let err=null;const h=katex.renderToString(t,{displayMode:d,throwOnError:false,strict:'ignore',errorCallback:e=>{err=String(e)}});if(err)bad.push([i,t,err]);return h});
fs.writeFileSync(process.argv[1]+'.out',JSON.stringify({out,bad}));"""
KATEX = os.path.abspath(os.environ.get("KATEX", "node_modules/katex"))
subprocess.run(["node", "-e", node, tmp, KATEX], check=True)
res = json.load(open(tmp + ".out"))
if res["bad"]:
    for b in res["bad"]: print("KATEX ERROR:", b)
    raise SystemExit(1)
it = iter(res["out"])
def rich(s):
    out, pos = [], 0
    for m in MATH.finditer(s):
        out.append(html.escape(s[pos:m.start()], quote=False)); out.append(next(it)); pos = m.end()
    out.append(html.escape(s[pos:], quote=False)); return "".join(out)
for o, k in each_rich():
    v = rich(getv(o, k))
    if k is None: o[0][o[1]] = v
    elif isinstance(o, tuple): o[0][o[1]] = (o[0][o[1]][0], v)
    else: o[k] = v
os.remove(tmp); os.remove(tmp + ".out")

# ------------------------------------------------------------------ layout
# Layered ("Sugiyama-style") layout. Column = longest chain of chapter results leading
# to the tile; a source tile is pulled right to sit just before its first use; cited
# external results sit one column before what cites them. Within a column, tiles start
# in thesis order and are then reordered by the average row of their neighbours
# (barycentre heuristic), alternating left and right sweeps, to reduce crossing arrows.
preds, succs = defaultdict(list), defaultdict(list)
for e in edges: preds[e["t"]].append(e["s"]); succs[e["s"]].append(e["t"])
ids = [t["id"] for t in T]; chap = [i for i in ids if not byid[i]["ext"]]
layer = {}
def L(i):
    if i in layer: return layer[i]
    ps = [p for p in preds[i] if not byid[p]["ext"]]
    layer[i] = 0 if not ps else 1 + max(L(p) for p in ps); return layer[i]
for i in chap: L(i)
for i in sorted(chap, key=lambda i: -layer[i]):
    if not [p for p in preds[i] if not byid[p]["ext"]] and succs[i]:
        layer[i] = max(layer[i], min(layer[t] for t in succs[i]) - 1)
for i in ids:
    if byid[i]["ext"]: layer[i] = max(0, min(layer[s] for s in succs[i]) - 1)
cols = defaultdict(list)
for i in ids: cols[layer[i]].append(i)
order = {}
for k in cols:
    cols[k].sort(key=lambda i: byid[i]["line"] or 10**6)
    for r, i in enumerate(cols[k]): order[i] = r
def bary(i, nb):
    xs = [order[j] for j in nb[i] if j in order]; return sum(xs) / len(xs) if xs else order[i]
for sw in range(10):
    ks = sorted(cols) if sw % 2 == 0 else sorted(cols, reverse=True)
    for k in ks:
        cols[k].sort(key=lambda i: bary(i, preds if sw % 2 == 0 else succs))
        for r, i in enumerate(cols[k]): order[i] = r
XL, YR = 310, 86
mx = max(len(v) for v in cols.values())
for k, col in cols.items():
    off = (mx - len(col)) * YR / 2
    for r, i in enumerate(col): byid[i]["x"], byid[i]["y"] = k * XL, off + r * YR
json.dump(dict(tiles=T, edges=edges, defs={k: dict(term=v[0], gloss=v[1]) for k, v in D.items()}),
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(len(T), "tiles,", len(edges), "arrows, math snippets rendered:", len(snips))
