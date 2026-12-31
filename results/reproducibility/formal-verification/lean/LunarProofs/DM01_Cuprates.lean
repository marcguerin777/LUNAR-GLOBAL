import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Analysis.SpecialFunctions.Pow.Real
import Mathlib.Data.Real.Basic
import Mathlib.Tactic

/-!
# Formalisation Lean 4 du modele cuprates DM01 (supraconductivite a haute T_c)

Ce module formalise les relations algebriques et analytiques du modele cuprates
implemente dans le noyau LUNAR (dm01_cuprates_l17_l21.nqs, soumission au
Discovered Materials Challenge).
-/

namespace LunarProofs.DM01

open Filter Topology

/-- Super-echange exact du dimere de Hubbard a 2 sites : (sqrt(U^2 + 16t^2) - U) / 2. -/
noncomputable def J_exact (t U : ℝ) : ℝ :=
  (Real.sqrt (U ^ 2 + 16 * t ^ 2) - U) / 2

/-- Limite de fort couplage (perturbation a l'ordre 2) : J_pert = 4 t^2 / U. -/
noncomputable def J_pert (t U : ℝ) : ℝ :=
  4 * t ^ 2 / U

theorem J_exact_rationalized {t U : ℝ} (ht : t ≠ 0) (hU : 0 ≤ U) :
    J_exact t U = 8 * t ^ 2 / (Real.sqrt (U ^ 2 + 16 * t ^ 2) + U) := by
  unfold J_exact
  have hrad : 0 ≤ U ^ 2 + 16 * t ^ 2 := by positivity
  have hsq : Real.sqrt (U ^ 2 + 16 * t ^ 2) ^ 2 = U ^ 2 + 16 * t ^ 2 := Real.sq_sqrt hrad
  have hden : 0 < Real.sqrt (U ^ 2 + 16 * t ^ 2) + U := by
    have : 0 < Real.sqrt (U ^ 2 + 16 * t ^ 2) := Real.sqrt_pos.mpr (by positivity)
    linarith
  rw [div_eq_div_iff (by norm_num) (ne_of_gt hden)]
  nlinarith

theorem J_exact_pos {t U : ℝ} (ht : t ≠ 0) (hU : 0 ≤ U) : 0 < J_exact t U := by
  rw [J_exact_rationalized ht hU]
  have h1 : 0 < 8 * t ^ 2 := by positivity
  have h2 : 0 < Real.sqrt (U ^ 2 + 16 * t ^ 2) + U := by
    have : 0 < Real.sqrt (U ^ 2 + 16 * t ^ 2) := Real.sqrt_pos.mpr (by positivity)
    linarith
  exact div_pos h1 h2

/-- Le super-echange exact est toujours strictement inferieur a la formule perturbative 4t^2/U. -/
theorem J_exact_lt_J_pert {t U : ℝ} (ht : t ≠ 0) (hU : 0 < U) :
    J_exact t U < J_pert t U := by
  rw [J_exact_rationalized ht (le_of_lt hU)]
  unfold J_pert
  have hgt : U < Real.sqrt (U ^ 2 + 16 * t ^ 2) := by
    have h1 : U ^ 2 < U ^ 2 + 16 * t ^ 2 := by linarith [sq_pos_of_ne_zero ht]
    have h2 : Real.sqrt (U ^ 2) < Real.sqrt (U ^ 2 + 16 * t ^ 2) :=
      Real.sqrt_lt_sqrt (sq_nonneg U) h1
    rwa [Real.sqrt_sq (le_of_lt hU)] at h2
  have hden : 0 < Real.sqrt (U ^ 2 + 16 * t ^ 2) + U := by linarith
  rw [div_lt_div_iff₀ hden hU]
  have ht2 : 0 < t ^ 2 := sq_pos_of_ne_zero ht
  nlinarith

/-- Convergence du rapport J_exact / (4t^2/U) vers 1 quand U -> +infty. -/
theorem J_exact_ratio_tendsto_one {t : ℝ} (ht : 0 < t) :
    Tendsto (fun U => J_exact t U / J_pert t U) atTop (𝓝 1) := by
  have hratio : ∀ᶠ U in atTop,
      J_exact t U / J_pert t U = 2 / (Real.sqrt (1 + 16 * (t / U) ^ 2) + 1) := by
    filter_upwards [eventually_gt_atTop (0 : ℝ)] with U hU
    rw [J_exact_rationalized (ne_of_gt ht) (le_of_lt hU)]
    unfold J_pert
    have hsqrt : Real.sqrt (U ^ 2 + 16 * t ^ 2) = U * Real.sqrt (1 + 16 * (t / U) ^ 2) := by
      have hrewrite : U ^ 2 + 16 * t ^ 2 = U ^ 2 * (1 + 16 * (t / U) ^ 2) := by
        field_simp
      rw [hrewrite, Real.sqrt_mul (sq_nonneg U), Real.sqrt_sq (le_of_lt hU)]
    rw [hsqrt]
    have ht2 : t ^ 2 ≠ 0 := by positivity
    have hU0 : U ≠ 0 := ne_of_gt hU
    have hden : Real.sqrt (1 + 16 * (t / U) ^ 2) + 1 ≠ 0 := by positivity
    field_simp
    ring
  refine Tendsto.congr' (EventuallyEq.symm hratio) ?_
  have htdiv : Tendsto (fun U : ℝ => t / U) atTop (𝓝 0) :=
    tendsto_const_nhds.div_atTop tendsto_id
  have hsq : Tendsto (fun U : ℝ => 1 + 16 * (t / U) ^ 2) atTop (𝓝 (1 + 16 * (0 : ℝ) ^ 2)) :=
    tendsto_const_nhds.add (tendsto_const_nhds.mul (htdiv.pow 2))
  simp only [zero_pow (by norm_num : 2 ≠ 0), mul_zero, add_zero] at hsq
  have hrt : Tendsto (fun U : ℝ => Real.sqrt (1 + 16 * (t / U) ^ 2) + 1) atTop (𝓝 (Real.sqrt 1 + 1)) :=
    (Real.continuous_sqrt.tendsto 1 |>.comp hsq).add tendsto_const_nhds
  simp only [Real.sqrt_one] at hrt
  have hfinal : Tendsto (fun U : ℝ => (2 : ℝ) / (Real.sqrt (1 + 16 * (t / U) ^ 2) + 1)) atTop (𝓝 ((2 : ℝ) / (1 + 1))) :=
    tendsto_const_nhds.div hrt (by norm_num)
  have h21 : (2 : ℝ) / (1 + 1) = 1 := by norm_num
  rwa [h21] at hfinal

/-- Ecart de Mott (approximation Hubbard I) : Delta_c(t, J) = max(0, 4t^2/J - 8t). -/
noncomputable def mottGap (t J : ℝ) : ℝ :=
  max 0 (4 * t ^ 2 / J - 8 * t)

/-- Critere exact d'isolant de Mott a p = 0 : Delta_c(t, J) > 0 <-> 0 < J < t / 2. -/
theorem mottGap_pos_iff {t J : ℝ} (ht : 0 < t) (hJ : 0 < J) :
    0 < mottGap t J ↔ J < t / 2 := by
  unfold mottGap
  simp only [lt_max_iff, lt_self_iff_false, false_or]
  rw [sub_pos, lt_div_iff₀ hJ]
  constructor <;> intro h <;> nlinarith

/-- Pour t = 430 meV (Pavarini), toute famille cuprate avec 0 < J < 215 meV est isolant de Mott. -/
theorem mottGap_cuprates_pos {J : ℝ} (hJ0 : 0 < J) (hJ : J < 215) :
    0 < mottGap 430 J :=
  (mottGap_pos_iff (by norm_num) hJ0).mpr (by linarith)

/-- Saut effectif d'Emery t_eff = t_pd^2 / Delta_pd. -/
noncomputable def emeryTeff (tpd Dpd : ℝ) : ℝ := tpd ^ 2 / Dpd

theorem emeryTeff_pos {tpd Dpd : ℝ} (ht : 0 < tpd) (hD : 0 < Dpd) :
    0 < emeryTeff tpd Dpd := by
  unfold emeryTeff; positivity

/-- Facteur de Presland f(p) = max(0, 1 - 82.6 (p - 0.16)^2). -/
noncomputable def presland (p : ℝ) : ℝ :=
  max 0 (1 - (826 / 10 : ℝ) * (p - 16 / 100) ^ 2)

theorem presland_nonneg (p : ℝ) : 0 ≤ presland p := le_max_left _ _

theorem presland_le_one (p : ℝ) : presland p ≤ 1 := by
  unfold presland
  exact max_le (by norm_num) (by nlinarith [sq_nonneg (p - 16 / 100)])

theorem presland_opt : presland (16 / 100) = 1 := by
  unfold presland; norm_num

theorem presland_symm (delta : ℝ) :
    presland (16 / 100 - delta) = presland (16 / 100 + delta) := by
  unfold presland
  congr 1
  ring

theorem presland_eq_one_iff (p : ℝ) : presland p = 1 ↔ p = 16 / 100 := by
  constructor
  · intro h
    unfold presland at h
    have h1 : 1 - (826 / 10 : ℝ) * (p - 16 / 100) ^ 2 = 1 := by
      rcases max_choice 0 (1 - (826 / 10 : ℝ) * (p - 16 / 100) ^ 2) with h0 | h1
      · linarith
      · linarith
    have hsq : (p - 16 / 100) ^ 2 = 0 := by linarith
    linarith [sq_eq_zero_iff.mp hsq]
  · intro h; rw [h]; exact presland_opt

theorem presland_pos_iff (p : ℝ) :
    0 < presland p ↔ (p - 16 / 100) ^ 2 < 10 / 826 := by
  unfold presland
  simp only [lt_max_iff, lt_self_iff_false, false_or]
  constructor <;> intro h <;> linarith

theorem presland_vanishes_at_zero : presland 0 = 0 := by
  unfold presland; norm_num

theorem presland_vanishes_at_030 : presland (30 / 100) = 0 := by
  unfold presland; norm_num

/-- Temperature de pseudogap T*(p) = (J / k_B) max(0, 1 - p / p*). -/
noncomputable def Tstar (J kB pStar p : ℝ) : ℝ :=
  (J / kB) * max 0 (1 - p / pStar)

theorem Tstar_nonneg {J kB pStar p : ℝ} (hJ : 0 ≤ J) (hkB : 0 < kB) :
    0 ≤ Tstar J kB pStar p := by
  unfold Tstar
  exact mul_nonneg (div_nonneg hJ (le_of_lt hkB)) (le_max_left _ _)

theorem Tstar_at_zero {J kB pStar : ℝ} :
    Tstar J kB pStar 0 = J / kB := by
  unfold Tstar
  simp [zero_div]

theorem Tstar_zero_above_pStar {J kB pStar p : ℝ} (hp : 0 < pStar) (hge : pStar ≤ p) :
    Tstar J kB pStar p = 0 := by
  unfold Tstar
  have h1 : 1 ≤ p / pStar := (one_le_div hp).mpr hge
  have hmax : max (0 : ℝ) (1 - p / pStar) = 0 := max_eq_left (by linarith)
  rw [hmax, mul_zero]

theorem Tstar_strictAnti_on_underdoped {J kB pStar p1 p2 : ℝ}
    (hJ : 0 < J) (hkB : 0 < kB) (hp : 0 < pStar)
    (h12 : p1 < p2) (h2 : p2 ≤ pStar) :
    Tstar J kB pStar p2 < Tstar J kB pStar p1 := by
  unfold Tstar
  have h1le : p1 / pStar < 1 := (div_lt_one hp).mpr (lt_of_lt_of_le h12 h2)
  have h2le : p2 / pStar ≤ 1 := (div_le_one hp).mpr h2
  have hlt : p1 / pStar < p2 / pStar := div_lt_div_of_pos_right h12 hp
  rw [max_eq_right (by linarith), max_eq_right (by linarith)]
  have hfac : 0 < J / kB := div_pos hJ hkB
  nlinarith

/-- Harmonique s-etendue g_s(k) = cos k_x + cos k_y. -/
noncomputable def g_s (kx ky : ℝ) : ℝ := Real.cos kx + Real.cos ky

/-- Harmonique d_{x^2 - y^2} g_d(k) = cos k_x - cos k_y. -/
noncomputable def g_d (kx ky : ℝ) : ℝ := Real.cos kx - Real.cos ky

/-- Identite exacte de factorisation du couplage d'echange sur reseau carre (Observable 3 DM01). -/
theorem magnetic_pairing_factorization (kx ky kx' ky' : ℝ) :
    Real.cos (kx - kx') + Real.cos (ky - ky') =
      (1 / 2 : ℝ) * (g_s kx ky * g_s kx' ky' + g_d kx ky * g_d kx' ky') +
      Real.sin kx * Real.sin kx' + Real.sin ky * Real.sin ky' := by
  unfold g_s g_d
  rw [Real.cos_sub, Real.cos_sub]
  ring

/-- Noeuds diagonaux exacts du gap d_{x^2 - y^2} : g_d(k, +-k) = 0. -/
theorem g_d_nodal_diag_pos (k : ℝ) : g_d k k = 0 := by
  unfold g_d; ring

theorem g_d_nodal_diag_neg (k : ℝ) : g_d k (-k) = 0 := by
  unfold g_d; rw [Real.cos_neg]; ring

/-- Changement de signe exact entre antinoeuds (pi, 0) et (0, pi). -/
theorem g_d_antinodal_sign :
    g_d Real.pi 0 = -2 ∧ g_d 0 Real.pi = 2 ∧ g_d Real.pi 0 = -g_d 0 Real.pi := by
  unfold g_d
  rw [Real.cos_pi, Real.cos_zero]
  norm_num

/-- Invariance C4 de l'onde s* et antisymetrie C4 de l'onde d_{x^2 - y^2}. -/
theorem g_s_C4_invariant (kx ky : ℝ) : g_s (-ky) kx = g_s kx ky := by
  unfold g_s; rw [Real.cos_neg]; ring

theorem g_d_C4_antisymm (kx ky : ℝ) : g_d (-ky) kx = -g_d kx ky := by
  unfold g_d; rw [Real.cos_neg]; ring

inductive Regime : Type
  | afMott
  | superconductor
  | pseudogap
  | strangeMetal
  | fermiLiquid
  | paraMott
  deriving DecidableEq, Repr

/-- Classification exacte implementee par dm01_regime dans dm01_cuprates_l17_l21.nqs. -/
noncomputable def classifyRegime (p T Tc TN Tst Tfl pAF pStar : ℝ) : Regime :=
  if T ≤ Tc then Regime.superconductor
  else if p < pAF then
    if T < TN then Regime.afMott
    else if T < Tst then Regime.paraMott
    else Regime.strangeMetal
  else if p < pStar then
    if T < Tst then Regime.pseudogap
    else Regime.strangeMetal
  else
    if T < Tfl then Regime.fermiLiquid
    else Regime.strangeMetal

theorem regime_superconductor_iff (p T Tc TN Tst Tfl pAF pStar : ℝ) :
    classifyRegime p T Tc TN Tst Tfl pAF pStar = Regime.superconductor ↔ T ≤ Tc := by
  unfold classifyRegime
  split_ifs <;> simp_all

theorem regime_strangeMetal_overdoped {p T Tc TN Tst Tfl pAF pStar : ℝ}
    (hAF : pAF ≤ pStar) (hp : pStar ≤ p) (hTc : Tc < T) (hTfl : Tfl ≤ T) :
    classifyRegime p T Tc TN Tst Tfl pAF pStar = Regime.strangeMetal := by
  unfold classifyRegime
  have h1 : ¬ T ≤ Tc := not_le.mpr hTc
  have h2 : ¬ p < pAF := not_lt.mpr (le_trans hAF hp)
  have h3 : ¬ p < pStar := not_lt.mpr hp
  have h4 : ¬ T < Tfl := not_lt.mpr hTfl
  simp [h1, h2, h3, h4]

/-- Nombre effectif de plans CuO2 sature dm01_n_eff(n) = min(3, max(1, n)). -/
def nEff (n : ℤ) : ℤ := min 3 (max 1 n)

theorem nEff_bounds (n : ℤ) : 1 ≤ nEff n ∧ nEff n ≤ 3 := by
  unfold nEff
  omega

end LunarProofs.DM01
