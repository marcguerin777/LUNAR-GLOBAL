# Research report | DM05 interface thermal conductance

**Marc Guérin, 23-year-old creator and independent developer of LUNAR OS**  
**Lausanne, Switzerland**

## Purpose

I present here the computational analysis of thermal conductance at material interfaces. The aim is to compare LUNAR OS predictions with published measurements and several reference methods.

## Data

The public dataset contains 17 absolute conductance values across four experimental systems. The reference methods do not all cover the same observations. In particular, DMM_FULL allows a comparison on the 14 temperature curves.

The measured quantity is interface thermal conductance, expressed in megawatts per square metre per kelvin (MW/m2/K).

## Results

| Model | Observations | Mean absolute error |
|---|---:|---:|
| LUNAR OS, out-of-fold predictions | 17 | 27.158 |
| LUNAR OS, shared curves | 14 | 20.691 |
| DMM_FULL, same curves | 14 | 38.075 |
| AGF_PETMAD, comparable observations | 17 | 132.374 |
| LUNAR OS, nested model selection, shared curves | 14 | 29.358 |

The like-for-like comparison with DMM_FULL uses 14 shared curves: 20.691 for LUNAR OS and 38.075 for DMM_FULL. This is a 45.7% lower error for LUNAR OS on that subset.

AGF_PETMAD is compared on 17 observations. This comparison must remain separate from the comparison on 14 curves.

## Effect of model selection

The selected formulation was chosen from 32 candidate architectures using the four available systems. When model selection is repeated using only the training systems in each fold, the error on the 14 shared curves rises to 29.358.

This difference shows that model selection has a measurable effect on performance. It must be considered in any independent reproduction.

## Physical checks

Three of the four documented checks are passed. The check associated with Chang fails. The benchmark contains only four experimental systems and does not establish general performance across all material interfaces.

## Atomic structures

I provide 18 structures in CIF and XYZ formats, together with a manifest. Their geometry, composition, interatomic distances and correspondence to the reference samples should be checked before experimental use.

## Conclusion and invitation to review

The result is interesting on the public measurements examined, but it remains limited by the size of the benchmark and by model-selection effects. It is not a new experimental validation.

I invite research teams in thermal science and materials science to inspect the data, verify the structures, reproduce the calculations and carry out new measurements. Discrepancies and unsuccessful reproductions should be documented just as carefully as confirmations.
