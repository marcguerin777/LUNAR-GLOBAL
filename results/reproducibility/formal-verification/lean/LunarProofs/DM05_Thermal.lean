import Mathlib.Analysis.SpecialFunctions.ExpDeriv
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Data.Real.Basic
import Mathlib.Tactic

/-!
# Formalisation Lean 4 du gabarit thermique DM05 (conductance d'interface G(T))

Ce module formalise le modele analytique de conductance thermique d'interface
implemente dans le noyau LUNAR (dm05_interface_gt.nqs, banc Discovered Materials
Grand Challenge 05) et prouve ses proprietes structurelles :
- positivite stricte de la conductance sur tout domaine physique admissible ;
- borne superieure par le modele de desaccord diffus (DMM) pour le gabarit sans
  parametre ajuste (t = 18) ;
- symetrie, bornes [0, 1] et homogeneite dimensionnelle de degre 0 du facteur
  de transmission acoustique tau_ac ;
- equivalence exacte entre la fonction tangente hyperbolique codee dans le noyau
  (exp(2u) - 1) / (exp(2u) + 1) et Real.tanh u ;
- monotonie stricte et limites asymptotiques en temperature du facteur anharmonique ;
- positivite et monotonie de la conductance en serie avec resistance electron-phonon.
-/

namespace LunarProofs.DM05

open scoped BigOperators
open Filter Topology

/-- Integrande de Debye f4(x) = x^4 e^x / (e^x - 1)^2. -/
noncomputable def debyeF4 (x : ℝ) : ℝ :=
  x ^ 4 * Real.exp x / (Real.exp x - 1) ^ 2

theorem debyeF4_pos {x : ℝ} (hx : 0 < x) : 0 < debyeF4 x := by
  unfold debyeF4
  have hexp : 1 < Real.exp x := Real.one_lt_exp_iff.mpr hx
  have hden : 0 < (Real.exp x - 1) ^ 2 := sq_pos_of_pos (sub_pos.mpr hexp)
  have hnum : 0 < x ^ 4 * Real.exp x := mul_pos (pow_pos hx 4) (Real.exp_pos x)
  exact div_pos hnum hden

/-- Point milieu de quadrature x_i = x_c (2i + 1) / (2 N_Q). -/
noncomputable def quadPoint (xc : ℝ) (NQ : ℕ) (i : ℕ) : ℝ :=
  xc * (2 * (i : ℝ) + 1) / (2 * (NQ : ℝ))

theorem quadPoint_pos {xc : ℝ} {NQ : ℕ} (hxc : 0 < xc) (hN : 0 < NQ) (i : ℕ) :
    0 < quadPoint xc NQ i := by
  unfold quadPoint
  have h1 : (0 : ℝ) < 2 * (i : ℝ) + 1 := by positivity
  have h2 : (0 : ℝ) < 2 * (NQ : ℝ) := by positivity
  exact div_pos (mul_pos hxc h1) h2

/-- Integrale de Debye discretisee par quadrature du point milieu (modele DMM). -/
noncomputable def J0 (xc : ℝ) (NQ : ℕ) : ℝ :=
  ∑ i ∈ Finset.range NQ, debyeF4 (quadPoint xc NQ i) * (xc / (NQ : ℝ))

theorem J0_pos {xc : ℝ} {NQ : ℕ} (hxc : 0 < xc) (hN : 0 < NQ) :
    0 < J0 xc NQ := by
  unfold J0
  have hne : (Finset.range NQ).Nonempty := ⟨0, Finset.mem_range.mpr hN⟩
  refine Finset.sum_pos (fun i _ => ?_) hne
  have hpt : 0 < quadPoint xc NQ i := quadPoint_pos hxc hN i
  have hstep : 0 < xc / (NQ : ℝ) := div_pos hxc (Nat.cast_pos.mpr hN)
  exact mul_pos (debyeF4_pos hpt) hstep

/-- Filtre de raideur interfaciale de Prasher : x_k^2 / (x^2 + x_k^2). -/
noncomputable def prasherWeight (x xk : ℝ) : ℝ :=
  xk ^ 2 / (x ^ 2 + xk ^ 2)

theorem prasherWeight_pos {x xk : ℝ} (hxk : 0 < xk) : 0 < prasherWeight x xk := by
  unfold prasherWeight
  have h1 : 0 < xk ^ 2 := sq_pos_of_pos hxk
  have h2 : 0 < x ^ 2 + xk ^ 2 := by positivity
  exact div_pos h1 h2

theorem prasherWeight_le_one {x xk : ℝ} (hxk : 0 < xk) : prasherWeight x xk ≤ 1 := by
  unfold prasherWeight
  have hden : 0 < x ^ 2 + xk ^ 2 := by positivity
  rw [div_le_one hden]
  linarith [sq_nonneg x]

theorem prasherWeight_lt_one {x xk : ℝ} (hx : 0 < x) (hxk : 0 < xk) :
    prasherWeight x xk < 1 := by
  unfold prasherWeight
  have hden : 0 < x ^ 2 + xk ^ 2 := by positivity
  rw [div_lt_one hden]
  linarith [sq_pos_of_pos hx]

/-- Integrale de Debye filtree par le ressort interfacial de Prasher (D5_JPHYS). -/
noncomputable def Jphys (xc xk : ℝ) (NQ : ℕ) : ℝ :=
  ∑ i ∈ Finset.range NQ,
    debyeF4 (quadPoint xc NQ i) * (xc / (NQ : ℝ)) * prasherWeight (quadPoint xc NQ i) xk

theorem Jphys_pos {xc xk : ℝ} {NQ : ℕ} (hxc : 0 < xc) (hxk : 0 < xk) (hN : 0 < NQ) :
    0 < Jphys xc xk NQ := by
  unfold Jphys
  have hne : (Finset.range NQ).Nonempty := ⟨0, Finset.mem_range.mpr hN⟩
  refine Finset.sum_pos (fun i _ => ?_) hne
  have hpt := quadPoint_pos hxc hN i
  have hstep : 0 < xc / (NQ : ℝ) := div_pos hxc (Nat.cast_pos.mpr hN)
  exact mul_pos (mul_pos (debyeF4_pos hpt) hstep) (prasherWeight_pos hxk)

theorem Jphys_lt_J0 {xc xk : ℝ} {NQ : ℕ} (hxc : 0 < xc) (hxk : 0 < xk) (hN : 0 < NQ) :
    Jphys xc xk NQ < J0 xc NQ := by
  unfold Jphys J0
  have hne : (Finset.range NQ).Nonempty := ⟨0, Finset.mem_range.mpr hN⟩
  refine Finset.sum_lt_sum_of_nonempty hne (fun i _ => ?_)
  have hpt := quadPoint_pos hxc hN i
  have hstep : 0 < xc / (NQ : ℝ) := div_pos hxc (Nat.cast_pos.mpr hN)
  have hterm : 0 < debyeF4 (quadPoint xc NQ i) * (xc / (NQ : ℝ)) :=
    mul_pos (debyeF4_pos hpt) hstep
  have hw : prasherWeight (quadPoint xc NQ i) xk < 1 := prasherWeight_lt_one hpt hxk
  nlinarith

/-- Facteur de transmission d'impedance acoustique tau_ac = 4 Z_A Z_B / (Z_A + Z_B)^2. -/
noncomputable def tauAc (ZA ZB : ℝ) : ℝ :=
  4 * ZA * ZB / (ZA + ZB) ^ 2

theorem tauAc_pos {ZA ZB : ℝ} (hA : 0 < ZA) (hB : 0 < ZB) : 0 < tauAc ZA ZB := by
  unfold tauAc; positivity

theorem tauAc_le_one {ZA ZB : ℝ} (hA : 0 < ZA) (hB : 0 < ZB) : tauAc ZA ZB ≤ 1 := by
  unfold tauAc
  have hden : 0 < (ZA + ZB) ^ 2 := by positivity
  rw [div_le_one hden]
  nlinarith [sq_nonneg (ZA - ZB)]

theorem tauAc_eq_one_iff {ZA ZB : ℝ} (hA : 0 < ZA) (hB : 0 < ZB) :
    tauAc ZA ZB = 1 ↔ ZA = ZB := by
  unfold tauAc
  have hden : (ZA + ZB) ^ 2 ≠ 0 := by positivity
  rw [div_eq_one_iff_eq hden]
  constructor
  · intro h
    have hsq : (ZA - ZB) ^ 2 = 0 := by linarith
    exact sub_eq_zero.mp (sq_eq_zero_iff.mp hsq)
  · intro h
    rw [h]; ring

theorem tauAc_symm (ZA ZB : ℝ) : tauAc ZA ZB = tauAc ZB ZA := by
  unfold tauAc; ring

theorem tauAc_homog {ZA ZB c : ℝ} (hc : 0 < c) :
    tauAc (c * ZA) (c * ZB) = tauAc ZA ZB := by
  unfold tauAc
  have hc2 : c ^ 2 ≠ 0 := by positivity
  have hnum : 4 * (c * ZA) * (c * ZB) = c ^ 2 * (4 * ZA * ZB) := by ring
  have hden : (c * ZA + c * ZB) ^ 2 = c ^ 2 * (ZA + ZB) ^ 2 := by ring
  rw [hnum, hden, mul_div_mul_left _ _ hc2]

/-- Densite reduite de phonons M(S_A, S_B) = S_A S_B / (S_A + S_B). -/
noncomputable def reducedM (SA SB : ℝ) : ℝ :=
  SA * SB / (SA + SB)

theorem reducedM_pos {SA SB : ℝ} (hA : 0 < SA) (hB : 0 < SB) : 0 < reducedM SA SB := by
  unfold reducedM; positivity

theorem reducedM_symm (SA SB : ℝ) : reducedM SA SB = reducedM SB SA := by
  unfold reducedM; ring

theorem reducedM_homog {SA SB c : ℝ} (hc : 0 < c) :
    reducedM (c * SA) (c * SB) = c * reducedM SA SB := by
  unfold reducedM
  have hc0 : c ≠ 0 := ne_of_gt hc
  have h1 : c * SA + c * SB = c * (SA + SB) := by ring
  have hnum : c * SA * (c * SB) = c * (c * (SA * SB)) := by ring
  rw [h1, hnum, mul_div_mul_left _ _ hc0, mul_div_assoc]

theorem reducedM_le_left {SA SB : ℝ} (hA : 0 < SA) (hB : 0 < SB) :
    reducedM SA SB ≤ SA := by
  unfold reducedM
  have hden : 0 < SA + SB := by linarith
  rw [div_le_iff₀ hden]
  nlinarith

/-- Formule exacte codee dans dm05_interface_gt.nqs (lignes 455-457) pour tanh(u). -/
noncomputable def kernelTanh (u : ℝ) : ℝ :=
  (Real.exp (2 * u) - 1) / (Real.exp (2 * u) + 1)

theorem kernelTanh_eq_tanh (u : ℝ) : kernelTanh u = Real.tanh u := by
  unfold kernelTanh
  rw [Real.tanh_eq_sinh_div_cosh, Real.sinh_eq, Real.cosh_eq]
  have he : Real.exp u ≠ 0 := ne_of_gt (Real.exp_pos u)
  have h2 : Real.exp (2 * u) = Real.exp u * Real.exp u := by
    rw [two_mul, Real.exp_add]
  have hneg : Real.exp (-u) = (Real.exp u)⁻¹ := Real.exp_neg u
  have hden1 : Real.exp (2 * u) + 1 ≠ 0 := by positivity
  have hden2 : (Real.exp u + Real.exp (-u)) / 2 ≠ 0 := by positivity
  rw [h2, hneg]
  field_simp

/-- Facteur anharmonique 1 + beta tanh(T / theta_c). -/
noncomputable def anharmFactor (beta T tc : ℝ) : ℝ :=
  1 + beta * Real.tanh (T / tc)

theorem tanh_pos_of_pos {u : ℝ} (hu : 0 < u) : 0 < Real.tanh u := by
  rw [← kernelTanh_eq_tanh]
  unfold kernelTanh
  have h1 : 1 < Real.exp (2 * u) := Real.one_lt_exp_iff.mpr (by linarith)
  exact div_pos (sub_pos.mpr h1) (by positivity)

theorem tanh_lt_one (u : ℝ) : Real.tanh u < 1 := by
  rw [← kernelTanh_eq_tanh]
  unfold kernelTanh
  have hden : 0 < Real.exp (2 * u) + 1 := by positivity
  rw [div_lt_one hden]
  linarith

theorem anharmFactor_ge_one {beta T tc : ℝ} (hb : 0 ≤ beta) (hT : 0 < T) (htc : 0 < tc) :
    1 ≤ anharmFactor beta T tc := by
  unfold anharmFactor
  have ht : 0 < Real.tanh (T / tc) := tanh_pos_of_pos (div_pos hT htc)
  nlinarith

theorem anharmFactor_pos {beta T tc : ℝ} (hb : 0 ≤ beta) (hT : 0 < T) (htc : 0 < tc) :
    0 < anharmFactor beta T tc := by
  linarith [anharmFactor_ge_one hb hT htc]

theorem anharmFactor_lt_one_add_beta {beta : ℝ} (hb : 0 < beta) (T tc : ℝ) :
    anharmFactor beta T tc < 1 + beta := by
  unfold anharmFactor
  have ht : Real.tanh (T / tc) < 1 := tanh_lt_one (T / tc)
  nlinarith

theorem anharmFactor_strictMono_T {beta tc T1 T2 : ℝ}
    (hb : 0 < beta) (htc : 0 < tc) (h12 : T1 < T2) :
    anharmFactor beta T1 tc < anharmFactor beta T2 tc := by
  unfold anharmFactor
  have hu : T1 / tc < T2 / tc := div_lt_div_of_pos_right h12 htc
  have hth : Real.tanh (T1 / tc) < Real.tanh (T2 / tc) := by
    rw [← kernelTanh_eq_tanh, ← kernelTanh_eq_tanh]
    unfold kernelTanh
    have he : Real.exp (2 * (T1 / tc)) < Real.exp (2 * (T2 / tc)) :=
      Real.exp_lt_exp.mpr (by linarith)
    have hd1 : 0 < Real.exp (2 * (T1 / tc)) + 1 := by positivity
    have hd2 : 0 < Real.exp (2 * (T2 / tc)) + 1 := by positivity
    rw [div_lt_div_iff₀ hd1 hd2]
    nlinarith
  nlinarith

theorem anharmFactor_tendsto_zero {beta tc : ℝ} :
    Tendsto (fun T => anharmFactor beta T tc) (𝓝 0) (𝓝 1) := by
  unfold anharmFactor
  have hdiv : Tendsto (fun T : ℝ => T / tc) (𝓝 0) (𝓝 (0 / tc)) :=
    (continuous_id.div_const tc).tendsto 0
  rw [zero_div] at hdiv
  have htanh : Tendsto (fun u : ℝ => Real.tanh u) (𝓝 0) (𝓝 0) := by
    have hc : Continuous (fun u : ℝ => (Real.exp (2 * u) - 1) / (Real.exp (2 * u) + 1)) := by
      refine Continuous.div ?_ ?_ (fun x => by positivity)
      · exact (Real.continuous_exp.comp (continuous_const.mul continuous_id)).sub continuous_const
      · exact (Real.continuous_exp.comp (continuous_const.mul continuous_id)).add continuous_const
    have h0 : Tendsto (fun u : ℝ => (Real.exp (2 * u) - 1) / (Real.exp (2 * u) + 1)) (𝓝 0)
        (𝓝 ((Real.exp (2 * 0) - 1) / (Real.exp (2 * 0) + 1))) := hc.tendsto 0
    simp only [mul_zero, Real.exp_zero, sub_self, zero_div] at h0
    refine h0.congr (fun u => kernelTanh_eq_tanh u)
  have hcomp := htanh.comp hdiv
  have hmul := (tendsto_const_nhds (x := beta)).mul hcomp
  have hadd := (tendsto_const_nhds (x := (1 : ℝ))).add hmul
  simpa using hadd

theorem anharmFactor_tendsto_atTop {beta tc : ℝ} (htc : 0 < tc) :
    Tendsto (fun T => anharmFactor beta T tc) atTop (𝓝 (1 + beta)) := by
  unfold anharmFactor
  have hdiv : Tendsto (fun T : ℝ => T / tc) atTop atTop :=
    Filter.Tendsto.atTop_div_const htc tendsto_id
  have htanh : Tendsto (fun u : ℝ => Real.tanh u) atTop (𝓝 1) := by
    have he : Tendsto (fun u : ℝ => Real.exp (-(2 * u))) atTop (𝓝 0) :=
      Real.tendsto_exp_atBot.comp
        (Filter.tendsto_neg_atTop_atBot.comp (Filter.Tendsto.const_mul_atTop (by norm_num) tendsto_id))
    have hrat : Tendsto (fun u : ℝ => (1 - Real.exp (-(2 * u))) / (1 + Real.exp (-(2 * u))))
        atTop (𝓝 ((1 - 0) / (1 + 0))) :=
      ((tendsto_const_nhds.sub he).div (tendsto_const_nhds.add he) (by norm_num))
    simp only [sub_zero, add_zero, div_one] at hrat
    refine hrat.congr (fun u => ?_)
    rw [← kernelTanh_eq_tanh]
    unfold kernelTanh
    have hp : Real.exp (2 * u) ≠ 0 := ne_of_gt (Real.exp_pos (2 * u))
    rw [Real.exp_neg]
    field_simp
  have hcomp := htanh.comp hdiv
  have hmul := (tendsto_const_nhds (x := beta)).mul hcomp
  have hadd := (tendsto_const_nhds (x := (1 : ℝ))).add hmul
  simpa using hadd

/-- Conductance DMM de reference pour une interface elementaire. -/
noncomputable def G_dmm (C0 SA SB T tc : ℝ) (NQ : ℕ) : ℝ :=
  C0 * reducedM SA SB * T ^ 3 * J0 (tc / T) NQ

/-- Gabarit sans parametre ajuste (t = 18) : DMM * filtre Prasher * tau_ac. -/
noncomputable def G_if_t18 (C0 SA SB ZA ZB T tc xk : ℝ) (NQ : ℕ) : ℝ :=
  C0 * reducedM SA SB * T ^ 3 * Jphys (tc / T) xk NQ * tauAc ZA ZB

/-- Gabarit retenu (t = 23) : t = 18 * facteur anharmonique + canal electronique. -/
noncomputable def G_if_t23 (C0 SA SB ZA ZB T tc xk beta Gel : ℝ) (NQ : ℕ) : ℝ :=
  G_if_t18 C0 SA SB ZA ZB T tc xk NQ * anharmFactor beta T tc + Gel

/-- Expression exacte executee par le noyau LUNAR utilisant kernelTanh. -/
noncomputable def G_if_t23_kernel (C0 SA SB ZA ZB T tc xk beta Gel : ℝ) (NQ : ℕ) : ℝ :=
  G_if_t18 C0 SA SB ZA ZB T tc xk NQ * (1 + beta * kernelTanh (T / tc)) + Gel

theorem G_if_t23_eq_kernel (C0 SA SB ZA ZB T tc xk beta Gel : ℝ) (NQ : ℕ) :
    G_if_t23 C0 SA SB ZA ZB T tc xk beta Gel NQ =
    G_if_t23_kernel C0 SA SB ZA ZB T tc xk beta Gel NQ := by
  unfold G_if_t23 G_if_t23_kernel anharmFactor
  rw [kernelTanh_eq_tanh]

theorem G_if_t18_pos {C0 SA SB ZA ZB T tc xk : ℝ} {NQ : ℕ}
    (hC0 : 0 < C0) (hSA : 0 < SA) (hSB : 0 < SB) (hZA : 0 < ZA) (hZB : 0 < ZB)
    (hT : 0 < T) (htc : 0 < tc) (hxk : 0 < xk) (hN : 0 < NQ) :
    0 < G_if_t18 C0 SA SB ZA ZB T tc xk NQ := by
  unfold G_if_t18
  have hM := reducedM_pos hSA hSB
  have hJ := Jphys_pos (div_pos htc hT) hxk hN
  have htau := tauAc_pos hZA hZB
  positivity

/-- Le gabarit sans parametre (t = 18) est strictement borne par la limite DMM. -/
theorem G_if_t18_lt_G_dmm {C0 SA SB ZA ZB T tc xk : ℝ} {NQ : ℕ}
    (hC0 : 0 < C0) (hSA : 0 < SA) (hSB : 0 < SB) (hZA : 0 < ZA) (hZB : 0 < ZB)
    (hT : 0 < T) (htc : 0 < tc) (hxk : 0 < xk) (hN : 0 < NQ) :
    G_if_t18 C0 SA SB ZA ZB T tc xk NQ < G_dmm C0 SA SB T tc NQ := by
  unfold G_if_t18 G_dmm
  have hpre : 0 < C0 * reducedM SA SB * T ^ 3 := by
    have hM := reducedM_pos hSA hSB
    positivity
  have hJlt : Jphys (tc / T) xk NQ < J0 (tc / T) NQ := Jphys_lt_J0 (div_pos htc hT) hxk hN
  have hJpos : 0 < Jphys (tc / T) xk NQ := Jphys_pos (div_pos htc hT) hxk hN
  have htau : tauAc ZA ZB ≤ 1 := tauAc_le_one hZA hZB
  have hpos1 : 0 < C0 * reducedM SA SB * T ^ 3 * Jphys (tc / T) xk NQ := mul_pos hpre hJpos
  have hstep1 : C0 * reducedM SA SB * T ^ 3 * Jphys (tc / T) xk NQ * tauAc ZA ZB ≤
      C0 * reducedM SA SB * T ^ 3 * Jphys (tc / T) xk NQ := by
    nlinarith
  have hstep2 : C0 * reducedM SA SB * T ^ 3 * Jphys (tc / T) xk NQ <
      C0 * reducedM SA SB * T ^ 3 * J0 (tc / T) NQ := by
    nlinarith
  linarith

theorem G_if_t23_pos {C0 SA SB ZA ZB T tc xk beta Gel : ℝ} {NQ : ℕ}
    (hC0 : 0 < C0) (hSA : 0 < SA) (hSB : 0 < SB) (hZA : 0 < ZA) (hZB : 0 < ZB)
    (hT : 0 < T) (htc : 0 < tc) (hxk : 0 < xk) (hb : 0 ≤ beta) (hGel : 0 ≤ Gel) (hN : 0 < NQ) :
    0 < G_if_t23 C0 SA SB ZA ZB T tc xk beta Gel NQ := by
  unfold G_if_t23
  have h18 := G_if_t18_pos hC0 hSA hSB hZA hZB hT htc hxk hN
  have ha := anharmFactor_pos hb hT htc
  linarith [mul_pos h18 ha]

/-- Mise en serie des interfaces et de la resistance electron-phonon R_ep. -/
noncomputable def G_series (Gs : List ℝ) (Rep : ℝ) : ℝ :=
  ((Gs.map (fun g => 1 / g)).sum + Rep)⁻¹

private theorem list_inv_sum_pos {Gs : List ℝ} (hne : Gs ≠ []) (hpos : ∀ g ∈ Gs, 0 < g) :
    0 < (Gs.map (fun g => 1 / g)).sum := by
  cases Gs with
  | nil => exact absurd rfl hne
  | cons g tl =>
    simp only [List.map_cons, List.sum_cons]
    have hg : 0 < 1 / g := div_pos one_pos (hpos g (by simp))
    have htl : 0 ≤ (tl.map (fun x => 1 / x)).sum := by
      apply List.sum_nonneg
      intro y hy
      rcases List.mem_map.mp hy with ⟨x, hx, rfl⟩
      exact le_of_lt (div_pos one_pos (hpos x (List.mem_cons_of_mem g hx)))
    linarith

theorem G_series_pos {Gs : List ℝ} {Rep : ℝ}
    (hne : Gs ≠ []) (hpos : ∀ g ∈ Gs, 0 < g) (hRep : 0 ≤ Rep) :
    0 < G_series Gs Rep := by
  unfold G_series
  exact inv_pos.mpr (by linarith [list_inv_sum_pos hne hpos])

theorem G_series_le_mem {Gs : List ℝ} {Rep g : ℝ}
    (hpos : ∀ x ∈ Gs, 0 < x) (hRep : 0 ≤ Rep) (hg : g ∈ Gs) :
    G_series Gs Rep ≤ g := by
  unfold G_series
  have hgpos : 0 < g := hpos g hg
  have hmem : 1 / g ∈ Gs.map (fun x => 1 / x) := List.mem_map.mpr ⟨g, hg, rfl⟩
  have hnonneg : ∀ y ∈ Gs.map (fun x => 1 / x), 0 ≤ y := by
    intro y hy
    rcases List.mem_map.mp hy with ⟨x, hx, rfl⟩
    exact le_of_lt (div_pos one_pos (hpos x hx))
  have hle : 1 / g ≤ (Gs.map (fun x => 1 / x)).sum := List.single_le_sum hnonneg _ hmem
  have hle2 : 1 / g ≤ (Gs.map (fun x => 1 / x)).sum + Rep := by linarith
  have h1 : g⁻¹ ≤ (Gs.map (fun x => 1 / x)).sum + Rep := by simpa [one_div] using hle2
  have hinv := inv_anti₀ (inv_pos.mpr hgpos) h1
  simpa using hinv

theorem G_series_strictAnti_Rep {Gs : List ℝ} {Rep1 Rep2 : ℝ}
    (hne : Gs ≠ []) (hpos : ∀ x ∈ Gs, 0 < x) (hR1 : 0 ≤ Rep1) (hlt : Rep1 < Rep2) :
    G_series Gs Rep2 < G_series Gs Rep1 := by
  unfold G_series
  have hs : 0 < (Gs.map (fun x => 1 / x)).sum := list_inv_sum_pos hne hpos
  exact inv_strictAnti₀ (by linarith) (by linarith)

/-- Moyenne geometrique utilisee pour agreger les structures equivalentes. -/
noncomputable def geomMean (n : ℕ) (f : Fin n → ℝ) : ℝ :=
  Real.exp ((∑ i : Fin n, Real.log (f i)) / (n : ℝ))

theorem geomMean_pos (n : ℕ) (f : Fin n → ℝ) : 0 < geomMean n f :=
  Real.exp_pos _

theorem geomMean_homog {n : ℕ} (hn : 0 < n) {c : ℝ} (hc : 0 < c) {f : Fin n → ℝ}
    (hf : ∀ i, 0 < f i) :
    geomMean n (fun i => c * f i) = c * geomMean n f := by
  unfold geomMean
  have hnR : (n : ℝ) ≠ 0 := Nat.cast_ne_zero.mpr (Nat.ne_of_gt hn)
  have hsum : (∑ i : Fin n, Real.log (c * f i)) = (n : ℝ) * Real.log c + ∑ i : Fin n, Real.log (f i) := by
    calc ∑ i : Fin n, Real.log (c * f i)
        = ∑ i : Fin n, (Real.log c + Real.log (f i)) := by
          refine Finset.sum_congr rfl (fun i _ => Real.log_mul (ne_of_gt hc) (ne_of_gt (hf i)))
      _ = (∑ _i : Fin n, Real.log c) + ∑ i : Fin n, Real.log (f i) := Finset.sum_add_distrib
      _ = (n : ℝ) * Real.log c + ∑ i : Fin n, Real.log (f i) := by simp
  rw [hsum, add_div, mul_div_cancel_left₀ _ hnR, Real.exp_add, Real.exp_log hc]

end LunarProofs.DM05
