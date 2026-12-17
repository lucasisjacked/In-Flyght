# Credits

This project is built on other people's work. This file lists what was taken from outside: the model, the connectome and its annotations, the software, the published experiments in the benchmark, the other papers that were read, and the things used on the project website. Pinned versions, commits and licenses are in [SOURCES.md](SOURCES.md).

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
- Python 3.13 with Cython, NumPy, SciPy, pandas, PyArrow, Matplotlib, Numba and cma (the CMA-ES optimizer). Versions are in `requirements.txt`.

## Finding the papers

The round-2 papers were found and checked with PubMed (NCBI E-utilities), Europe PMC, OpenAlex and NIH's PMC Article Datasets on AWS. The Shiu et al. supplementary tables came from Springer Nature. Paper text is copyrighted and is not stored in this repo.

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

## Other papers that were read

The round-2 search found 348 candidate papers, and 166 were read for rows. 32 of those are in the benchmark (above). The other 134 are listed here. No rows from them are in the benchmark.

### Rows were written, none are in the benchmark (63 papers)

Some of these could not be matched to FlyWire neurons and some rows were set aside after review.

- Ache, J. M. et al. (2019). Neural Basis for Looming Size and Velocity Encoding in the Drosophila Giant Fiber Escape Pathway. *Current Biology*. [10.1016/j.cub.2019.01.079](https://doi.org/10.1016/j.cub.2019.01.079)
- Alpert, M. H. et al. (2022). A thermometer circuit for hot temperature adjusts Drosophila behavior to persistent heat. *Current Biology*. [10.1016/j.cub.2022.07.060](https://doi.org/10.1016/j.cub.2022.07.060)
- Awata, H. et al. (2019). The neural circuit linking mushroom body parallel circuits induces memory consolidation in Drosophila. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.1901292116](https://doi.org/10.1073/pnas.1901292116)
- Barber, A. F. et al. (2021). Drosophila clock cells use multiple mechanisms to transmit time-of-day signals in the brain. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.2019826118](https://doi.org/10.1073/pnas.2019826118)
- Bohra, A. A. et al. (2018). Identification of a Single Pair of Interneurons for Bitter Taste Processing in the Drosophila Brain. *Current Biology*. [10.1016/j.cub.2018.01.084](https://doi.org/10.1016/j.cub.2018.01.084)
- Chang, A. E. B. et al. (2016). A Mechanosensory Circuit that Mixes Opponent Channels to Produce Selectivity for Complex Stimulus Features. *Neuron*. [10.1016/j.neuron.2016.09.059](https://doi.org/10.1016/j.neuron.2016.09.059)
- Cheriyamkunnel, S. J. et al. (2021). A neuronal mechanism controlling the choice between feeding and sexual behaviors in Drosophila. *Current Biology*. [10.1016/j.cub.2021.07.029](https://doi.org/10.1016/j.cub.2021.07.029)
- Chiu, H. et al. (2021). A circuit logic for sexually shared and dimorphic aggressive behaviors in Drosophila. *Cell*. [10.1016/j.cell.2020.11.048](https://doi.org/10.1016/j.cell.2020.11.048)
- Clowney, E. J. et al. (2015). Multimodal Chemosensory Circuits Controlling Male Courtship in Drosophila. *Neuron*. [10.1016/j.neuron.2015.07.025](https://doi.org/10.1016/j.neuron.2015.07.025)
- Cohn, R. et al. (2015). Coordinated and Compartmentalized Neuromodulation Shapes Sensory Processing in Drosophila. *Cell*. [10.1016/j.cell.2015.11.019](https://doi.org/10.1016/j.cell.2015.11.019)
- Dolan, M.-J. et al. (2018). Communication from Learned to Innate Olfactory Processing Centers Is Required for Memory Retrieval in Drosophila. *Neuron*. [10.1016/j.neuron.2018.08.037](https://doi.org/10.1016/j.neuron.2018.08.037)
- Falt, T. et al. (2026). Vectorial efference copy and visuomotor transformation through gap junctions. *bioRxiv*. [10.64898/2026.08.11.744090](https://doi.org/10.64898/2026.08.11.744090)
- Feng, K. et al. (2014). Ascending SAG Neurons Control Sexual Receptivity of Drosophila Females. *Neuron*. [10.1016/j.neuron.2014.05.017](https://doi.org/10.1016/j.neuron.2014.05.017)
- Fişek, M. & Wilson, R. I. (2014). Stereotyped connectivity and computations in higher-order olfactory neurons. *Nature Neuroscience*. [10.1038/nn.3613](https://doi.org/10.1038/nn.3613)
- Frank, D. D. et al. (2015). Temperature representation in the Drosophila brain. *Nature*. [10.1038/nature14284](https://doi.org/10.1038/nature14284)
- Frank, D. D. et al. (2017). Early Integration of Temperature and Humidity Stimuli in the Drosophila Brain. *Current Biology*. [10.1016/j.cub.2017.06.077](https://doi.org/10.1016/j.cub.2017.06.077)
- Fujiwara, T. et al. (2022). Walking strides direct rapid and flexible recruitment of visual circuits for course control in Drosophila. *Neuron*. [10.1016/j.neuron.2022.04.008](https://doi.org/10.1016/j.neuron.2022.04.008)
- Gallio, M. et al. (2011). The Coding of Temperature in the Drosophila Brain. *Cell*. [10.1016/j.cell.2011.01.028](https://doi.org/10.1016/j.cell.2011.01.028)
- Guo, F. et al. (2018). A Circadian Output Circuit Controls Sleep-Wake Arousal in Drosophila. *Neuron*. [10.1016/j.neuron.2018.09.002](https://doi.org/10.1016/j.neuron.2018.09.002)
- Handler, A. et al. (2019). Distinct Dopamine Receptor Pathways Underlie the Temporal Sensitivity of Associative Learning. *Cell*. [10.1016/j.cell.2019.05.040](https://doi.org/10.1016/j.cell.2019.05.040)
- Hattori, D. et al. (2017). Representations of Novelty and Familiarity in a Mushroom Body Compartment. *Cell*. [10.1016/j.cell.2017.04.028](https://doi.org/10.1016/j.cell.2017.04.028)
- Hige, T. et al. (2015). Heterosynaptic Plasticity Underlies Aversive Olfactory Learning in Drosophila. *Neuron*. [10.1016/j.neuron.2015.11.003](https://doi.org/10.1016/j.neuron.2015.11.003)
- Hu, A. et al. (2010). Functional feedback from mushroom bodies to antennal lobes in the Drosophila olfactory pathway. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.0914912107](https://doi.org/10.1073/pnas.0914912107)
- Ishida, I. G. et al. (2026). Neuronal calcium spikes enable vector inversion in the Drosophila brain. *Cell*. [10.1016/j.cell.2025.11.040](https://doi.org/10.1016/j.cell.2025.11.040)
- Jacobs, R. V. et al. (2024). Overlap and divergence of neural circuits mediating distinct behavioral responses to sugar. *Cell Reports*. [10.1016/j.celrep.2024.114782](https://doi.org/10.1016/j.celrep.2024.114782)
- Jeanne, J. M. et al. (2018). The Organization of Projections from Olfactory Glomeruli onto Higher-Order Neurons. *Neuron*. [10.1016/j.neuron.2018.05.011](https://doi.org/10.1016/j.neuron.2018.05.011)
- Jourjine, N. et al. (2016). Coupled Sensing of Hunger and Thirst Signals Balances Sugar and Water Consumption. *Cell*. [10.1016/j.cell.2016.06.046](https://doi.org/10.1016/j.cell.2016.06.046)
- Jung, Y. et al. (2020). Neurons that Function within an Integrator to Promote a Persistent Behavioral State in Drosophila. *Neuron*. [10.1016/j.neuron.2019.10.028](https://doi.org/10.1016/j.neuron.2019.10.028)
- Kain, P. & Dahanukar, A. A. (2015). Secondary Taste Neurons that Convey Sweet Taste and Starvation in the Drosophila Brain. *Neuron*. [10.1016/j.neuron.2015.01.005](https://doi.org/10.1016/j.neuron.2015.01.005)
- King, A. N. et al. (2017). A Peptidergic Circuit Links the Circadian Clock to Locomotor Activity. *Current Biology*. [10.1016/j.cub.2017.05.089](https://doi.org/10.1016/j.cub.2017.05.089)
- Lamaze, A. et al. (2018). A Wake-Promoting Circadian Output Circuit in Drosophila. *Current Biology*. [10.1016/j.cub.2018.07.024](https://doi.org/10.1016/j.cub.2018.07.024)
- Lehnert, B. P. et al. (2013). Distinct Roles of TRP Channels in Auditory Transduction and Amplification in Drosophila. *Neuron*. [10.1016/j.neuron.2012.11.030](https://doi.org/10.1016/j.neuron.2012.11.030)
- Lewis, L. et al. (2015). A Higher Brain Circuit for Immediate Integration of Conflicting Sensory Information in Drosophila. *Current Biology*. [10.1016/j.cub.2015.07.015](https://doi.org/10.1016/j.cub.2015.07.015)
- Li, J. et al. (2025). Functional imaging and connectome analyses reveal organizing principles of taste circuits in Drosophila. *Current Biology*. [10.1016/j.cub.2025.04.035](https://doi.org/10.1016/j.cub.2025.04.035)
- Liang, L. et al. (2013). GABAergic Projection Neurons Route Selective Olfactory Inputs to Specific Higher-Order Neurons. *Neuron*. [10.1016/j.neuron.2013.06.014](https://doi.org/10.1016/j.neuron.2013.06.014)
- Liang, X. et al. (2019). Morning and Evening Circadian Pacemakers Independently Drive Premotor Centers via a Specific Dopamine Relay. *Neuron*. [10.1016/j.neuron.2019.03.028](https://doi.org/10.1016/j.neuron.2019.03.028)
- Liang, X. et al. (2023). Polyphasic circadian neural circuits drive differential activities in multiple downstream rhythmic centers. *Current Biology*. [10.1016/j.cub.2022.12.025](https://doi.org/10.1016/j.cub.2022.12.025)
- Liu, S. et al. (2016). Sleep Drive Is Encoded by Neural Plastic Changes in a Dedicated Circuit. *Cell*. [10.1016/j.cell.2016.04.013](https://doi.org/10.1016/j.cell.2016.04.013)
- Liu, Q. et al. (2017). Branch-specific plasticity of a bifunctional dopamine circuit encodes protein hunger. *Science*. [10.1126/science.aal3245](https://doi.org/10.1126/science.aal3245)
- Lyu, C. et al. (2022). Building an allocentric travelling direction signal via vector computation. *Nature*. [10.1038/s41586-021-04067-0](https://doi.org/10.1038/s41586-021-04067-0)
- Mabuchi, Y. et al. (2023). Visual feedback neurons fine-tune Drosophila male courtship via GABA-mediated inhibition. *Current Biology*. [10.1016/j.cub.2023.08.034](https://doi.org/10.1016/j.cub.2023.08.034)
- Mann, K. J. et al. (2013). A Pair of Interneurons Influences the Choice between Feeding and Locomotion in Drosophila. *Neuron*. [10.1016/j.neuron.2013.06.018](https://doi.org/10.1016/j.neuron.2013.06.018)
- Manoim, J. E. et al. (2022). Lateral axonal modulation is required for stimulus-specific olfactory conditioning in Drosophila. *Current Biology*. [10.1016/j.cub.2022.09.007](https://doi.org/10.1016/j.cub.2022.09.007)
- Mauss, A. S. et al. (2014). Optogenetic and Pharmacologic Dissection of Feedforward Inhibition in Drosophila Motion Vision. *Journal of Neuroscience*. [10.1523/JNEUROSCI.3938-13.2014](https://doi.org/10.1523/JNEUROSCI.3938-13.2014)
- Oh, Y. et al. (2021). Periphery signals generated by Piezo-mediated stomach stretch and Neuromedin-mediated glucose load regulate the Drosophila brain nutrient sensor. *Neuron*. [10.1016/j.neuron.2021.04.028](https://doi.org/10.1016/j.neuron.2021.04.028)
- Okubo, T. S. et al. (2020). A Neural Network for Wind-Guided Compass Navigation. *Neuron*. [10.1016/j.neuron.2020.06.022](https://doi.org/10.1016/j.neuron.2020.06.022)
- Olsen, S. R. & Wilson, R. I. (2008). Lateral presynaptic inhibition mediates gain control in an olfactory circuit. *Nature*. [10.1038/nature06864](https://doi.org/10.1038/nature06864)
- Pacheco, D. A. et al. (2021). Auditory activity is diverse and widespread throughout the central brain of Drosophila. *Nature Neuroscience*. [10.1038/s41593-020-00743-y](https://doi.org/10.1038/s41593-020-00743-y)
- Pavlowsky, A. et al. (2018). A GABAergic Feedback Shapes Dopaminergic Input on the Drosophila Mushroom Body to Promote Appetitive Long-Term Memory. *Current Biology*. [10.1016/j.cub.2018.04.040](https://doi.org/10.1016/j.cub.2018.04.040)
- Pool, A. et al. (2014). Four GABAergic Interneurons Impose Feeding Restraint in Drosophila. *Neuron*. [10.1016/j.neuron.2014.05.006](https://doi.org/10.1016/j.neuron.2014.05.006)
- Raccuglia, D. et al. (2019). Network-Specific Synchronization of Electrical Slow-Wave Oscillations Regulates Sleep Drive in Drosophila. *Current Biology*. [10.1016/j.cub.2019.08.070](https://doi.org/10.1016/j.cub.2019.08.070)
- Schlichting, M. et al. (2016). A Neural Network Underlying Circadian Entrainment and Photoperiodic Adjustment of Sleep and Activity in Drosophila. *Journal of Neuroscience*. [10.1523/jneurosci.0992-16.2016](https://doi.org/10.1523/jneurosci.0992-16.2016)
- Siju, K. P. et al. (2020). Valence and State-Dependent Population Coding in Dopaminergic Neurons in the Fly Mushroom Body. *Current Biology*. [10.1016/j.cub.2020.04.037](https://doi.org/10.1016/j.cub.2020.04.037)
- Snell, N. J. et al. (2022). Complex representation of taste quality by second-order gustatory neurons in Drosophila. *Current Biology*. [10.1016/j.cub.2022.07.048](https://doi.org/10.1016/j.cub.2022.07.048)
- Sten, T. H. et al. (2021). Sexual arousal gates visual processing during Drosophila courtship. *Nature*. [10.1038/s41586-021-03714-w](https://doi.org/10.1038/s41586-021-03714-w)
- Suver, M. P. et al. (2019). Encoding of Wind Direction by Central Neurons in Drosophila. *Neuron*. [10.1016/j.neuron.2019.03.012](https://doi.org/10.1016/j.neuron.2019.03.012)
- Tabuchi, M. et al. (2018). Clock-Generated Temporal Codes Determine Synaptic Plasticity to Control Sleep. *Cell*. [10.1016/j.cell.2018.09.016](https://doi.org/10.1016/j.cell.2018.09.016)
- Taisz, I. et al. (2023). Generating parallel representations of position and identity in the olfactory system. *Cell*. [10.1016/j.cell.2023.04.038](https://doi.org/10.1016/j.cell.2023.04.038)
- Turner‐Evans, D. B. et al. (2021). The neuroanatomical ultrastructure and function of a biological ring attractor. *Neuron*. [10.1016/j.neuron.2021.04.016](https://doi.org/10.1016/j.neuron.2021.04.016)
- Wang, K. et al. (2014). Parallel pathways convey olfactory information with opposite polarities in Drosophila. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.1317911111](https://doi.org/10.1073/pnas.1317911111)
- Watanabe, K. et al. (2017). A Circuit Node that Integrates Convergent Input from Neuromodulatory and Social Behavior-Promoting Neurons to Control Aggression in Drosophila. *Neuron*. [10.1016/j.neuron.2017.08.017](https://doi.org/10.1016/j.neuron.2017.08.017)
- Yapici, N. et al. (2016). A Taste Circuit that Regulates Ingestion by Integrating Food and Hunger Signals. *Cell*. [10.1016/j.cell.2016.02.061](https://doi.org/10.1016/j.cell.2016.02.061)
- Zeng, J. et al. (2023). Local 5-HT signaling bi-directionally regulates the coincidence time window for associative learning. *Neuron*. [10.1016/j.neuron.2022.12.034](https://doi.org/10.1016/j.neuron.2022.12.034)

### Read, no rows written (71 papers)

The experiments did not fit the benchmark. In most, the stimulus was an odor, sound or visual display instead of a named neuron type, or the readout was behavior only. Some were atlas or tool papers, and a few were about larvae or other species.

- Ahmed, M. et al. (2023). Input density tunes Kenyon cell sensory responses in the Drosophila mushroom body. *Current Biology*. [10.1016/j.cub.2023.05.064](https://doi.org/10.1016/j.cub.2023.05.064)
- Alekseyenko, O. V. et al. (2019). Serotonergic Modulation of Aggression in Drosophila Involves GABAergic and Cholinergic Opposing Pathways. *Current Biology*. [10.1016/j.cub.2019.05.070](https://doi.org/10.1016/j.cub.2019.05.070)
- Ammer, G. et al. (2022). Anatomical distribution and functional roles of electrical synapses in Drosophila. *Current Biology*. [10.1016/j.cub.2022.03.040](https://doi.org/10.1016/j.cub.2022.03.040)
- Azevedo, A. W. & Wilson, R. I. (2017). Active Mechanisms of Vibration Encoding and Frequency Filtering in Central Mechanosensory Neurons. *Neuron*. [10.1016/j.neuron.2017.09.004](https://doi.org/10.1016/j.neuron.2017.09.004)
- Baker, C. A. et al. (2022). Neural network organization for courtship-song feature detection in Drosophila. *Current Biology*. [10.1016/j.cub.2022.06.019](https://doi.org/10.1016/j.cub.2022.06.019)
- Bhandawat, V. et al. (2007). Sensory processing in the Drosophila antennal lobe increases reliability and separability of ensemble odor representations. *Nature Neuroscience*. [10.1038/nn1976](https://doi.org/10.1038/nn1976)
- Bilz, F. et al. (2020). Visualization of a Distributed Synaptic Memory Code in the Drosophila Brain. *Neuron*. [10.1016/j.neuron.2020.03.010](https://doi.org/10.1016/j.neuron.2020.03.010)
- Brezovec, B. E. et al. (2024). Mapping the neural dynamics of locomotion across the Drosophila brain. *Current Biology*. [10.1016/j.cub.2023.12.063](https://doi.org/10.1016/j.cub.2023.12.063)
- Cao, G. & Nitabach, M. N. (2008). Circadian Control of Membrane Excitability in Drosophila melanogaster Lateral Ventral Clock Neurons. *Journal of Neuroscience*. [10.1523/JNEUROSCI.1503-08.2008](https://doi.org/10.1523/JNEUROSCI.1503-08.2008)
- Castillo, L. et al. (2026). Cellular and functional dissection of the octopaminergic and tyraminergic system in the Drosophila brain. *Current Biology*. [10.1016/j.cub.2026.07.076](https://doi.org/10.1016/j.cub.2026.07.076)
- Cavanaugh, D. J. et al. (2014). Identification of a Circadian Output Circuit for Rest:Activity Rhythms in Drosophila. *Cell*. [10.1016/j.cell.2014.02.024](https://doi.org/10.1016/j.cell.2014.02.024)
- Clemens, J. et al. (2015). Connecting Neural Codes with Behavior in the Auditory System of Drosophila. *Neuron*. [10.1016/j.neuron.2015.08.014](https://doi.org/10.1016/j.neuron.2015.08.014)
- Croke, H. et al. (2026). Drosophila DNp03 descending neurons serve as a hub within a flight saccade network. *Current Biology*. [10.1016/j.cub.2025.11.035](https://doi.org/10.1016/j.cub.2025.11.035)
- Davie, K. et al. (2018). A Single-Cell Transcriptome Atlas of the Aging Drosophila Brain. *Cell*. [10.1016/j.cell.2018.05.057](https://doi.org/10.1016/j.cell.2018.05.057)
- Dawydow, A. et al. (2014). Channelrhodopsin-2–XXL, a powerful optogenetic tool for low-light applications. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.1408269111](https://doi.org/10.1073/pnas.1408269111)
- Deng, B. et al. (2019). Chemoconnectomics: Mapping Chemical Transmission in Drosophila. *Neuron*. [10.1016/j.neuron.2019.01.045](https://doi.org/10.1016/j.neuron.2019.01.045)
- Deutsch, D. S. et al. (2019). Shared Song Detector Neurons in Drosophila Male and Female Brains Drive Sex-Specific Behaviors. *Current Biology*. [10.1016/j.cub.2019.08.008](https://doi.org/10.1016/j.cub.2019.08.008)
- Diao, F. et al. (2015). Plug-and-Play Genetic Access to Drosophila Cell Types using Exchangeable Exon Cassettes. *Cell Reports*. [10.1016/j.celrep.2015.01.059](https://doi.org/10.1016/j.celrep.2015.01.059)
- Erickson, A. et al. (2026). A neural circuit mediating altitude control in Drosophila. *Current Biology*. [10.1016/j.cub.2026.10.049](https://doi.org/10.1016/j.cub.2026.10.049)
- Eschbach, C. et al. (2025). A multisensory, bidirectional, valence encoder guides behavioral decisions. *bioRxiv*. [10.1101/2025.09.26.678749](https://doi.org/10.1101/2025.09.26.678749)
- Feng, G. et al. (2018). Control of Sleep Onset by Shal/Kv4 Channels in Drosophila Circadian Neurons. *Journal of Neuroscience*. [10.1523/jneurosci.0777-18.2018](https://doi.org/10.1523/jneurosci.0777-18.2018)
- Fernández-Chiappe, F. et al. (2021). High-Frequency Neuronal Bursting is Essential for Circadian and Sleep Behaviors in Drosophila. *Journal of Neuroscience*. [10.1523/jneurosci.2322-20.2020](https://doi.org/10.1523/jneurosci.2322-20.2020)
- Flourakis, M. et al. (2015). A Conserved Bicycle Model for Circadian Clock Control of Membrane Excitability. *Cell*. [10.1016/j.cell.2015.07.036](https://doi.org/10.1016/j.cell.2015.07.036)
- Gouwens, N. W. & Wilson, R. I. (2009). Signal Propagation in Drosophila Central Neurons. *Journal of Neuroscience*. [10.1523/JNEUROSCI.0764-09.2009](https://doi.org/10.1523/JNEUROSCI.0764-09.2009)
- Hamada, F. N. et al. (2008). An internal thermal sensor controlling temperature preference in Drosophila. *Nature*. [10.1038/nature07001](https://doi.org/10.1038/nature07001)
- Janssens, J. et al. (2022). Decoding gene regulation in the fly brain. *Nature*. [10.1038/s41586-021-04262-z](https://doi.org/10.1038/s41586-021-04262-z)
- Joesch, M. et al. (2008). Response Properties of Motion-Sensitive Visual Interneurons in the Lobula Plate of Drosophila melanogaster. *Current Biology*. [10.1016/j.cub.2008.02.022](https://doi.org/10.1016/j.cub.2008.02.022)
- Jones, B. M. W. et al. (2025). Descending neurons integrate learnt information from mushroom body with context to promote escape behaviour. *bioRxiv*. [10.1101/2025.09.30.679458](https://doi.org/10.1101/2025.09.30.679458)
- Kim, H. et al. (2020). Wiring patterns from auditory sensory neurons to the escape and song‐relay pathways in fruit flies. *The Journal of Comparative Neurology*. [10.1002/cne.24877](https://doi.org/10.1002/cne.24877)
- Klapoetke, N. C. et al. (2022). A functionally ordered visual feature map in the Drosophila brain. *Neuron*. [10.1016/j.neuron.2022.02.013](https://doi.org/10.1016/j.neuron.2022.02.013)
- Kohatsu, S. et al. (2011). Female Contact Activates Male-Specific Interneurons that Trigger Stereotypic Courtship Behavior in Drosophila. *Neuron*. [10.1016/j.neuron.2010.12.017](https://doi.org/10.1016/j.neuron.2010.12.017)
- Kondo, S. et al. (2020). Neurochemical Organization of the Drosophila Brain Visualized by Endogenously Tagged Neurotransmitter Receptors. *Cell Reports*. [10.1016/j.celrep.2019.12.018](https://doi.org/10.1016/j.celrep.2019.12.018)
- Konstantinides, N. et al. (2018). Phenotypic Convergence: Distinct Transcription Factors Regulate Common Terminal Features. *Cell*. [10.1016/j.cell.2018.05.021](https://doi.org/10.1016/j.cell.2018.05.021)
- Kurmangaliyev, Y. Z. et al. (2020). Transcriptional Programs of Circuit Assembly in the Drosophila Visual System. *Neuron*. [10.1016/j.neuron.2020.10.006](https://doi.org/10.1016/j.neuron.2020.10.006)
- Li, H. et al. (2017). Classifying Drosophila Olfactory Projection Neuron Subtypes by Single-Cell RNA Sequencing. *Cell*. [10.1016/j.cell.2017.10.019](https://doi.org/10.1016/j.cell.2017.10.019)
- Li, H. et al. (2022). Fly Cell Atlas: A single-nucleus transcriptomic atlas of the adult fruit fly. *Science*. [10.1126/science.abk2432](https://doi.org/10.1126/science.abk2432)
- Liang, X. et al. (2016). Synchronous Drosophila circadian pacemakers display nonsynchronous Ca 2+ rhythms in vivo. *Science*. [10.1126/science.aad3997](https://doi.org/10.1126/science.aad3997)
- Liang, X. et al. (2017). A Series of Suppressive Signals within the Drosophila Circadian Neural Circuit Generates Sequential Daily Outputs. *Neuron*. [10.1016/j.neuron.2017.05.007](https://doi.org/10.1016/j.neuron.2017.05.007)
- Lima, S. Q. & Miesenböck, G. (2005). Remote Control of Behavior through Genetically Targeted Photostimulation of Neurons. *Cell*. [10.1016/j.cell.2005.02.004](https://doi.org/10.1016/j.cell.2005.02.004)
- Liu, J. et al. (2023). Alleviation of thermal nociception depends on heat-sensitive neurons and a TRP channel in the brain. *Current Biology*. [10.1016/j.cub.2023.04.055](https://doi.org/10.1016/j.cub.2023.04.055)
- Mamiya, A. & Dickinson, M. H. (2015). Antennal Mechanosensory Neurons Mediate Wing Motor Reflexes in Flying Drosophila. *Journal of Neuroscience*. [10.1523/JNEUROSCI.0034-15.2015](https://doi.org/10.1523/JNEUROSCI.0034-15.2015)
- Mann, K. J. et al. (2017). Whole-Brain Calcium Imaging Reveals an Intrinsic Functional Network in Drosophila. *Current Biology*. [10.1016/j.cub.2017.06.076](https://doi.org/10.1016/j.cub.2017.06.076)
- Mann, K. J. et al. (2021). Coupling of activity, metabolism and behaviour across the Drosophila brain. *Nature*. [10.1038/s41586-021-03497-0](https://doi.org/10.1038/s41586-021-03497-0)
- Marin, E. C. et al. (2020). Connectomics Analysis Reveals First-, Second-, and Third-Order Thermosensory and Hygrosensory Neurons in the Adult Drosophila Brain. *Current Biology*. [10.1016/j.cub.2020.06.028](https://doi.org/10.1016/j.cub.2020.06.028)
- Miyashita, T. et al. (2012). Mg2+ Block of Drosophila NMDA Receptors Is Required for Long-Term Memory Formation and CREB-Dependent Gene Expression. *Neuron*. [10.1016/j.neuron.2012.03.039](https://doi.org/10.1016/j.neuron.2012.03.039)
- Mohammad, F. et al. (2017). Optogenetic inhibition of behavior with anion channelrhodopsins. *Nature Methods*. [10.1038/nmeth.4148](https://doi.org/10.1038/nmeth.4148)
- Nuñez, K. M. et al. (2026). Hunger recruits a parallel circuit encoding alcohol reward. *Current Biology*. [10.1016/j.cub.2026.09.057](https://doi.org/10.1016/j.cub.2026.09.057)
- Omoto, J. J. et al. (2017). Visual Input to the Drosophila Central Complex by Developmentally and Functionally Distinct Neuronal Populations. *Current Biology*. [10.1016/j.cub.2017.02.063](https://doi.org/10.1016/j.cub.2017.02.063)
- Otto, N. et al. (2020). Input Connectivity Reveals Additional Heterogeneity of Dopaminergic Reinforcement in Drosophila. *Current Biology*. [10.1016/j.cub.2020.05.077](https://doi.org/10.1016/j.cub.2020.05.077)
- Parisky, K. M. et al. (2008). PDF Cells Are a GABA-Responsive Wake-Promoting Component of the Drosophila Sleep Circuit. *Neuron*. [10.1016/j.neuron.2008.10.042](https://doi.org/10.1016/j.neuron.2008.10.042)
- Patella, P. & Wilson, R. I. (2018). Functional Maps of Mechanosensory Features in the Drosophila Brain. *Current Biology*. [10.1016/j.cub.2018.02.074](https://doi.org/10.1016/j.cub.2018.02.074)
- Randel, N. et al. (2025). Combining brain-wide activity imaging with electron microscopy reveals a distributed brain network for processing threatening somatosensory stimuli. *bioRxiv*. [10.1101/2025.09.25.678485](https://doi.org/10.1101/2025.09.25.678485)
- Ribeiro, I. et al. (2018). Visual Projection Neurons Mediating Directed Courtship in Drosophila. *Cell*. [10.1016/j.cell.2018.06.020](https://doi.org/10.1016/j.cell.2018.06.020)
- Ros, I. G. et al. (2024). Descending control and regulation of spontaneous flight turns in Drosophila. *Current Biology*. [10.1016/j.cub.2023.12.047](https://doi.org/10.1016/j.cub.2023.12.047)
- Salman, F. et al. (2026). Connectivity of serotonin neurons reveals a constrained inhibitory subnetwork within the olfactory system. *Journal of Neurophysiology*. [10.1152/jn.00571.2025](https://doi.org/10.1152/jn.00571.2025)
- Schnell, B. et al. (2017). A Descending Neuron Correlated with the Rapid Steering Maneuvers of Flying Drosophila. *Current Biology*. [10.1016/j.cub.2017.03.004](https://doi.org/10.1016/j.cub.2017.03.004)
- Schwarz, J. E. et al. (2021). Hugin + neurons provide a link between sleep homeostat and circadian clock neurons. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.2111183118](https://doi.org/10.1073/pnas.2111183118)
- Shang, Y. et al. (2007). Excitatory Local Circuits and Their Implications for Olfactory Processing in the Fly Antennal Lobe. *Cell*. [10.1016/j.cell.2006.12.034](https://doi.org/10.1016/j.cell.2006.12.034)
- Shang, Y. et al. (2008). Light-arousal and circadian photoreception circuits intersect at the large PDF cells of the Drosophila brain. *Proceedings of the National Academy of Sciences*. [10.1073/pnas.0809577105](https://doi.org/10.1073/pnas.0809577105)
- Sheeba, V. et al. (2008). Large Ventral Lateral Neurons Modulate Arousal and Sleep in Drosophila. *Current Biology*. [10.1016/j.cub.2008.08.033](https://doi.org/10.1016/j.cub.2008.08.033)
- Sten, T. H. et al. (2025). Male-male interactions shape mate selection in Drosophila. *Cell*. [10.1016/j.cell.2025.01.008](https://doi.org/10.1016/j.cell.2025.01.008)
- Suver, M. P. et al. (2016). An Array of Descending Visual Interneurons Encoding Self-Motion in Drosophila. *Journal of Neuroscience*. [10.1523/JNEUROSCI.2277-16.2016](https://doi.org/10.1523/JNEUROSCI.2277-16.2016)
- Tadres, D. et al. (2025). An essential experimental control for functional connectivity mapping with optogenetics. *Genetics*. [10.1093/genetics/iyaf174](https://doi.org/10.1093/genetics/iyaf174)
- Talay, M. et al. (2017). Transsynaptic Mapping of Second-Order Taste Neurons in Flies by trans-Tango. *Neuron*. [10.1016/j.neuron.2017.10.011](https://doi.org/10.1016/j.neuron.2017.10.011)
- Tanaka, R. & Clark, D. A. (2020). Object-Displacement-Sensitive Visual Neurons Drive Freezing in Drosophila. *Current Biology*. [10.1016/j.cub.2020.04.068](https://doi.org/10.1016/j.cub.2020.04.068)
- Turner, M. H. et al. (2021). The connectome predicts resting-state functional connectivity across the Drosophila brain. *Current Biology*. [10.1016/j.cub.2021.03.004](https://doi.org/10.1016/j.cub.2021.03.004)
- Vaughan, A. et al. (2014). Neural Pathways for the Detection and Discrimination of Conspecific Song in D. melanogaster. *Current Biology*. [10.1016/j.cub.2014.03.048](https://doi.org/10.1016/j.cub.2014.03.048)
- Wilson, R. I. & Laurent, G. (2005). Role of GABAergic Inhibition in Shaping Odor-Evoked Spatiotemporal Patterns in the Drosophila Antennal Lobe. *Journal of Neuroscience*. [10.1523/JNEUROSCI.2070-05.2005](https://doi.org/10.1523/JNEUROSCI.2070-05.2005)
- Wu, C. et al. (2011). Heterotypic Gap Junctions between Two Neurons in the Drosophila Brain Are Critical for Memory. *Current Biology*. [10.1016/j.cub.2011.02.041](https://doi.org/10.1016/j.cub.2011.02.041)
- Yoshikawa, S. et al. (2024). Mechanosensory and command contributions to the Drosophila grooming sequence. *Current Biology*. [10.1016/j.cub.2024.04.003](https://doi.org/10.1016/j.cub.2024.04.003)
- Zhang, S. X. et al. (2025). Stochastic neuropeptide signals compete to calibrate the rate of satiation. *Nature*. [10.1038/s41586-024-08164-8](https://doi.org/10.1038/s41586-024-08164-8)

## Project website

- Music: "Cipher" by LEMMiNO, licensed CC BY-SA 4.0. The track is from the video "LEMMiNO - Cipher (BGM)" on the LEMMiNO Music channel. LEMMiNO is the artist and author of the track, and no separate composer is listed.
- 3D fly model: "3D DROSOPHILA FLY MODEL" by joaquinvilla (Joaquin Villa) on Sketchfab. It is a 3D-printed fruit fly anatomical model made with the School of Biosciences at the University of Birmingham, with Dr. Alicia Hidalgo and Dr. Parastoo J. The fly image in the page header was rendered from this model.
- Rendering: the fly image was rendered with [three.js](https://threejs.org) (MIT license).
- Font: [Archivo](https://github.com/Omnibus-Type/Archivo), designed by Omnibus-Type (SIL Open Font License 1.1).
- Neuron positions in the brain image are from the FlyWire annotations listed above (release v3.2.0).

