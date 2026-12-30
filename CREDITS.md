# Credits

This project is built on other people's work. This file lists what was taken from outside: the model, the connectome and its annotations, the software, the published experiments in the benchmark, and the things used on the project website. `get_data.sh` pins the versions of the downloaded code and data.

The authors and groups below did not review or endorse this project.

## The model

- Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210-219. [10.1038/s41586-024-07763-9](https://doi.org/10.1038/s41586-024-07763-9). This is the model the project reproduces and tests. The code and connectome files are from [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model) (MIT license, Copyright (c) 2023 Philip Shiu and Nico Spiller, kept in `third_party/LICENSE-Shiu`). Supplementary Tables 1-12 from the paper were also used. 112 of the benchmark rows come from this paper.

## Connectome and annotations

- Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature*. [10.1038/s41586-024-07558-y](https://doi.org/10.1038/s41586-024-07558-y). The FlyWire connectome, versions 630 and 783. It is the work of the FlyWire consortium and its proofreaders.
- Zheng, Z. et al. (2018). A complete electron microscopy volume of the brain of adult *Drosophila melanogaster*. *Cell*. [10.1016/j.cell.2018.06.019](https://doi.org/10.1016/j.cell.2018.06.019). The electron microscopy volume FlyWire was reconstructed from.
- Buhmann, J. et al. (2021). Automatic detection of synaptic partners in a whole-brain *Drosophila* electron microscopy data set. *Nature Methods*. [10.1038/s41592-021-01183-7](https://doi.org/10.1038/s41592-021-01183-7). Synapse detection behind the synapse counts.
- Eckstein, N. et al. (2024). Neurotransmitter classification from electron microscopy images at synaptic sites in *Drosophila melanogaster*. *Cell*. [10.1016/j.cell.2024.03.016](https://doi.org/10.1016/j.cell.2024.03.016). The predicted neurotransmitters that set the sign of each connection.
- Schlegel, P. et al. (2024). Whole-brain annotation and multi-connectome cell typing of *Drosophila*. *Nature*. [10.1038/s41586-024-07686-5](https://doi.org/10.1038/s41586-024-07686-5). Neuron annotations, from [flyconnectome/flywire_annotations](https://github.com/flyconnectome/flywire_annotations), release v3.2.0.
- [FlyBase anatomy ontology (FBbt)](https://github.com/FlyBase/drosophila-anatomy-developmental-ontology), release 2026-11-02. Used to match older cell-type names to FlyWire types through synonyms.
- Calle-Schuler, S. A. et al. (2026). A comprehensive mechanosensory connectome reveals a somatotopically organized neural circuit architecture controlling stimulus-aimed grooming of the *Drosophila* head. *eLife*. [10.7554/eLife.108044](https://doi.org/10.7554/eLife.108044). The aBN2 neuron IDs come from its Supplementary file 16.

## Data and files from benchmark papers

- Franconville, R., Beron, C. & Jayaraman, V. (2018) released data, from [romainfr/CX-Functional-Website](https://github.com/romainfr/CX-Functional-Website) (Janelia Research Campus Software License 1.2). Numbers were read from it and nothing was copied into this repo.
- Article XML for figure legends and tables, from [elifesciences/elife-article-xml](https://github.com/elifesciences/elife-article-xml): Franconville et al. (2018), and Hulse, B. K. et al. (2021). A connectome of the Drosophila central complex reveals network motifs suitable for flexible navigation and context-dependent action selection. *eLife* 10, e66039. [10.7554/eLife.66039](https://doi.org/10.7554/eLife.66039)

## Software

- Brian2, for the spiking simulations: Stimberg, M., Brette, R. & Goodman, D. F. M. (2019). Brian 2, an intuitive and efficient neural simulator. *eLife* 8, e47314. [10.7554/eLife.47314](https://doi.org/10.7554/eLife.47314)
- Python 3.13 with NumPy, SciPy, pandas, PyArrow, Numba and cma (the CMA-ES optimizer). Versions are in `requirements.txt`.

## Published experiments in the benchmark

Every benchmark row names its paper and figure. Row counts below are usable rows.

### First benchmark (200 rows, 4 papers)

- Franconville, R. et al. (2018). Building a functional connectome of the Drosophila central complex. *eLife*. [10.7554/eLife.37017](https://doi.org/10.7554/eLife.37017) (46 rows)
- Hampel, S. et al. (2015). A neural command circuit for grooming movement control. *eLife*. [10.7554/eLife.08758](https://doi.org/10.7554/eLife.08758) (7 rows)
- Shiu, P. K. et al. (2022). Taste quality and hunger interactions in a feeding sensorimotor circuit. *eLife*. [10.7554/eLife.79887](https://doi.org/10.7554/eLife.79887) (35 rows)
- Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature*. [10.1038/s41586-024-07763-9](https://doi.org/10.1038/s41586-024-07763-9) (112 rows)

### Round 2 (88 rows, 32 papers)

- Alpert, M. H. et al. (2020). A Circuit Encoding Absolute Cold Temperature in Drosophila. *Current Biology*. [10.1016/j.cub.2020.04.038](https://doi.org/10.1016/j.cub.2020.04.038) (2 rows)
- Bidaye, S. S. et al. (2020). Two Brain Pathways Initiate Distinct Forward Walking Programs in Drosophila. *Neuron*. [10.1016/j.neuron.2020.07.032](https://doi.org/10.1016/j.neuron.2020.07.032) (4 rows)
- Coates, K. E. et al. (2017). Identified Serotonergic Modulatory Neurons Have Heterogeneous Synaptic Connectivity within the Olfactory System of Drosophila. *Journal of Neuroscience*. [10.1523/JNEUROSCI.0192-17.2017](https://doi.org/10.1523/JNEUROSCI.0192-17.2017) (1 row)
- Fisher, Y. E. et al. (2019). Sensorimotor experience remaps visual input to a heading-direction network. *Nature*. [10.1038/s41586-019-1772-4](https://doi.org/10.1038/s41586-019-1772-4) (2 rows)
- Frighetto, G. et al. (2026). Electrical synapses mediate visual orientation behavior. *Current Biology*. [10.1016/j.cub.2026.09.060](https://doi.org/10.1016/j.cub.2026.09.060) (1 row)
- Gordon, M. D. & Scott, K. (2009). Motor Control in a Drosophila Taste Circuit. *Neuron*. [10.1016/j.neuron.2008.12.033](https://doi.org/10.1016/j.neuron.2008.12.033) (1 row)
- Green, J. et al. (2017). A neural circuit architecture for angular integration in Drosophila. *Nature*. [10.1038/nature22343](https://doi.org/10.1038/nature22343) (2 rows)
- Harris, D. T. et al. (2015). Representations of Taste Modality in the Drosophila Brain. *Neuron*. [10.1016/j.neuron.2015.05.026](https://doi.org/10.1016/j.neuron.2015.05.026) (1 row)
- Ho, M. C. W. et al. (2022). Sleep need-dependent changes in functional connectivity facilitate transmission of homeostatic sleep drive. *Current Biology*. [10.1016/j.cub.2022.09.048](https://doi.org/10.1016/j.cub.2022.09.048) (1 row)
- Hong, E. J. & Wilson, R. I. (2015). Simultaneous Encoding of Odors by Channels with Diverse Sensitivity to Inhibition. *Neuron*. [10.1016/j.neuron.2014.12.040](https://doi.org/10.1016/j.neuron.2014.12.040) (10 rows)
- Huang, J. et al. (2010). Functional Connectivity and Selective Odor Responses of Excitatory Local Interneurons in Drosophila Antennal Lobe. *Neuron*. [10.1016/j.neuron.2010.08.025](https://doi.org/10.1016/j.neuron.2010.08.025) (1 row)
- Huoviala, P. et al. (2018). Neural circuit basis of aversive odour processing in Drosophila from sensory input to descending output. *bioRxiv*. [10.1101/394403](https://doi.org/10.1101/394403) (2 rows)
- Inada, K. et al. (2017). Origins of Cell-Type-Specific Olfactory Processing in the Drosophila Mushroom Body Circuit. *Neuron*. [10.1016/j.neuron.2017.06.039](https://doi.org/10.1016/j.neuron.2017.06.039) (3 rows)
- Jeanne, J. M. & Wilson, R. I. (2015). Convergence, Divergence, and Reconvergence in a Feedforward Network Improves Neural Speed and Accuracy. *Neuron*. [10.1016/j.neuron.2015.10.018](https://doi.org/10.1016/j.neuron.2015.10.018) (1 row)
- Kazama, H. & Wilson, R. I. (2008). Homeostatic Matching and Nonlinear Amplification at Identified Central Synapses. *Neuron*. [10.1016/j.neuron.2008.02.030](https://doi.org/10.1016/j.neuron.2008.02.030) (6 rows)
- Keleş, M. F. et al. (2020). Inhibitory Interactions and Columnar Inputs to an Object Motion Detector in Drosophila. *Cell Reports*. [10.1016/j.celrep.2020.01.061](https://doi.org/10.1016/j.celrep.2020.01.061) (3 rows)
- Kim, H. S. et al. (2025). Divergent short-term plasticity creates parallel pathways for computation and behavior in an olfactory circuit. *Current Biology*. [10.1016/j.cub.2025.05.051](https://doi.org/10.1016/j.cub.2025.05.051) (5 rows)
- Kohl, J. et al. (2013). A Bidirectional Circuit Switch Reroutes Pheromone Signals in Male and Female Brains. *Cell*. [10.1016/j.cell.2013.11.025](https://doi.org/10.1016/j.cell.2013.11.025) (2 rows)
- Liu, W. W. & Wilson, R. I. (2013). Glutamate is an inhibitory neurotransmitter in the Drosophila olfactory system. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.1220560110](https://doi.org/10.1073/pnas.1220560110) (3 rows)
- Lu, J. et al. (2022). Transforming representations of movement from body- to world-centric space. *Nature*. [10.1038/s41586-021-04191-x](https://doi.org/10.1038/s41586-021-04191-x) (1 row)
- Mauss, A. S. et al. (2015). Neural Circuit to Integrate Opposing Motions in the Visual Field. *Cell*. [10.1016/j.cell.2015.06.035](https://doi.org/10.1016/j.cell.2015.06.035) (1 row)
- Muraro, N. I. & Ceriani, M. F. (2015). Acetylcholine from Visual Circuits Modulates the Activity of Arousal Neurons in Drosophila. *Journal of Neuroscience*. [10.1523/JNEUROSCI.1571-15.2015](https://doi.org/10.1523/JNEUROSCI.1571-15.2015) (1 row)
- Nagel, K. I. & Wilson, R. I. (2016). Mechanisms Underlying Population Response Dynamics in Inhibitory Interneurons of the Drosophila Antennal Lobe. *Journal of Neuroscience*. [10.1523/JNEUROSCI.3887-15.2016](https://doi.org/10.1523/JNEUROSCI.3887-15.2016) (1 row)
- Olsen, S. R. et al. (2007). Excitatory Interactions between Olfactory Processing Channels in the Drosophila Antennal Lobe. *Neuron*. [10.1016/j.neuron.2007.03.010](https://doi.org/10.1016/j.neuron.2007.03.010) (6 rows)
- Root, C. M. et al. (2008). A Presynaptic Gain Control Mechanism Fine-Tunes Olfactory Behavior. *Neuron*. [10.1016/j.neuron.2008.07.003](https://doi.org/10.1016/j.neuron.2008.07.003) (3 rows)
- Sayın, S. et al. (2019). A Neural Circuit Arbitrates between Persistence and Withdrawal in Hungry Drosophila. *Neuron*. [10.1016/j.neuron.2019.07.028](https://doi.org/10.1016/j.neuron.2019.07.028) (1 row)
- Suzuki, Y. et al. (2020). A Population of Interneurons Signals Changes in the Basal Concentration of Serotonin and Mediates Gain Control in the Drosophila Antennal Lobe. *Current Biology*. [10.1016/j.cub.2020.01.018](https://doi.org/10.1016/j.cub.2020.01.018) (4 rows)
- von Reyn, C. R. et al. (2017). Feature Integration Drives Probabilistic Behavior in the Drosophila Escape Response. *Neuron*. [10.1016/j.neuron.2017.05.036](https://doi.org/10.1016/j.neuron.2017.05.036) (2 rows)
- Wang, F. et al. (2020). Neural circuitry linking mating and egg laying in Drosophila females. *Nature*. [10.1038/s41586-020-2055-9](https://doi.org/10.1038/s41586-020-2055-9) (9 rows)
- Yaksi, E. & Wilson, R. I. (2010). Electrical Coupling between Olfactory Glomeruli. *Neuron*. [10.1016/j.neuron.2010.08.041](https://doi.org/10.1016/j.neuron.2010.08.041) (2 rows)
- Yao, Z. et al. (2012). Analysis of functional neuronal connectivity in the Drosophila brain. *Journal of Neurophysiology*. [10.1152/jn.00110.2012](https://doi.org/10.1152/jn.00110.2012) (1 row)
- Yao, Z. & Scott, K. (2022). Serotonergic neurons translate taste detection into internal nutrient regulation. *Neuron*. [10.1016/j.neuron.2021.12.028](https://doi.org/10.1016/j.neuron.2021.12.028) (5 rows)

## Project website

- Music: "Cipher" by LEMMiNO, licensed CC BY-SA 4.0. The track is from the video "LEMMiNO - Cipher (BGM)" on the LEMMiNO Music channel. LEMMiNO is the artist and author of the track, and no separate composer is listed.
- 3D fly model: "3D DROSOPHILA FLY MODEL" by joaquinvilla (Joaquin Villa) on Sketchfab. It is a 3D-printed fruit fly anatomical model made with the School of Biosciences at the University of Birmingham, with Dr. Alicia Hidalgo and Dr. Parastoo J. The fly image in the page header was rendered from this model.
- Rendering: the fly image was rendered with [three.js](https://threejs.org) (MIT license).
- Font: [Archivo](https://github.com/Omnibus-Type/Archivo), designed by Omnibus-Type (SIL Open Font License 1.1).
- Neuron positions in the brain image are from the FlyWire annotations listed above (release v3.2.0).

