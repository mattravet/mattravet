"""
Regression to the Mean: The Coaching Illusion Simulator

This script demonstrates how selecting "worst performers" for intervention
will ALWAYS show improvement - even when performance is entirely random.

The scenario: Workers process inventory. Some weeks have mislabeled or
difficult batches that increase defect rates. Management selects the
workers with the highest defect rates for "coaching." The next week,
these workers show dramatic improvement. Management concludes coaching works.

Reality: It's regression to the mean. Pure statistics. No intervention needed.

Author: Matt Ravet
Inspired by Daniel Kahneman's flight instructor story from "Thinking, Fast and Slow"
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from typing import Tuple, List
import warnings
warnings.filterwarnings('ignore')

# Set random seed for reproducibility (comment out for different results each run)
np.random.seed(42)


def simulate_worker_performance(
    n_workers: int = 50,
    n_weeks: int = 10,
    base_defect_rate: float = 0.05,
    noise_std: float = 0.025
) -> pd.DataFrame:
    """
    Simulate worker defect rates over time.

    Key assumption: ALL workers have the SAME true skill level.
    Variation comes entirely from random factors (batch difficulty,
    environmental conditions, measurement error, etc.)

    Args:
        n_workers: Number of workers to simulate
        n_weeks: Number of weeks to simulate
        base_defect_rate: The true underlying defect rate for ALL workers
        noise_std: Standard deviation of random noise (batch difficulty, etc.)

    Returns:
        DataFrame with workers as rows and weeks as columns
    """
    # Generate random noise for each worker-week combination
    # This represents batch difficulty, environmental factors, etc.
    noise = np.random.normal(0, noise_std, (n_workers, n_weeks))

    # All workers have the same base rate - differences are PURELY random
    defect_rates = base_defect_rate + noise

    # Clip to valid range [0, 1]
    defect_rates = np.clip(defect_rates, 0, 1)

    # Create DataFrame
    workers = [f"Worker_{i+1:02d}" for i in range(n_workers)]
    weeks = [f"Week_{i+1}" for i in range(n_weeks)]

    return pd.DataFrame(defect_rates, index=workers, columns=weeks)


def select_worst_performers(
    df: pd.DataFrame,
    week: str,
    n_select: int = 5
) -> List[str]:
    """Select workers with highest defect rates in a given week."""
    return df[week].nlargest(n_select).index.tolist()


def analyze_coaching_effect(
    df: pd.DataFrame,
    selection_week: str,
    followup_week: str,
    n_coached: int = 5
) -> dict:
    """
    Analyze the apparent effect of 'coaching' the worst performers.

    Args:
        df: Performance data
        selection_week: Week used to select worst performers
        followup_week: Week to measure 'improvement'
        n_coached: Number of workers selected for coaching

    Returns:
        Dictionary with analysis results
    """
    # Select worst performers
    coached_workers = select_worst_performers(df, selection_week, n_coached)

    # Get their performance in both weeks
    before = df.loc[coached_workers, selection_week]
    after = df.loc[coached_workers, followup_week]

    # Calculate "improvement"
    improvement = before.mean() - after.mean()
    pct_improvement = (improvement / before.mean()) * 100

    # Compare to non-coached workers
    non_coached = df.index.difference(coached_workers)
    non_coached_before = df.loc[non_coached, selection_week]
    non_coached_after = df.loc[non_coached, followup_week]

    return {
        'coached_workers': coached_workers,
        'coached_before': before.mean(),
        'coached_after': after.mean(),
        'improvement': improvement,
        'pct_improvement': pct_improvement,
        'non_coached_before': non_coached_before.mean(),
        'non_coached_after': non_coached_after.mean(),
        'non_coached_change': non_coached_before.mean() - non_coached_after.mean()
    }


def run_multiple_simulations(
    n_simulations: int = 1000,
    n_workers: int = 50,
    n_coached: int = 5
) -> pd.DataFrame:
    """
    Run many simulations to prove coaching 'works' every time.

    This is the key demonstration: even with ZERO intervention,
    selecting worst performers will show improvement in the next period.
    """
    results = []

    for i in range(n_simulations):
        # Fresh random data each simulation
        np.random.seed(None)  # Remove seed for true randomness
        df = simulate_worker_performance(n_workers=n_workers)

        # Analyze "coaching effect" between Week 1 and Week 2
        analysis = analyze_coaching_effect(df, 'Week_1', 'Week_2', n_coached)

        results.append({
            'simulation': i + 1,
            'coached_before': analysis['coached_before'],
            'coached_after': analysis['coached_after'],
            'improvement': analysis['improvement'],
            'pct_improvement': analysis['pct_improvement'],
            'showed_improvement': analysis['improvement'] > 0
        })

    return pd.DataFrame(results)


def create_visualizations(df: pd.DataFrame, analysis: dict, sim_results: pd.DataFrame):
    """Create comprehensive visualizations demonstrating regression to the mean."""

    fig, axes = plt.subplots(2, 2, figsize=(14, 12))
    fig.suptitle('Regression to the Mean: The Coaching Illusion', fontsize=16, fontweight='bold')

    # Plot 1: Before/After comparison for "coached" workers
    ax1 = axes[0, 0]
    coached = analysis['coached_workers']
    x = range(len(coached))
    before = df.loc[coached, 'Week_1'].values
    after = df.loc[coached, 'Week_2'].values

    width = 0.35
    ax1.bar([i - width/2 for i in x], before * 100, width, label='Week 1 (Selected)', color='#e74c3c', alpha=0.8)
    ax1.bar([i + width/2 for i in x], after * 100, width, label='Week 2 (After "Coaching")', color='#27ae60', alpha=0.8)
    ax1.set_xlabel('Worker')
    ax1.set_ylabel('Defect Rate (%)')
    ax1.set_title('The "Coached" Workers Show Dramatic Improvement!')
    ax1.set_xticks(x)
    ax1.set_xticklabels([w.replace('Worker_', 'W') for w in coached], rotation=45)
    ax1.legend()
    ax1.axhline(y=5, color='gray', linestyle='--', alpha=0.5, label='True Average (5%)')

    # Add improvement annotation
    avg_before = np.mean(before) * 100
    avg_after = np.mean(after) * 100
    ax1.annotate(f'Average "Improvement": {avg_before - avg_after:.1f}%\n({analysis["pct_improvement"]:.0f}% reduction!)',
                xy=(0.95, 0.95), xycoords='axes fraction',
                ha='right', va='top',
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.8),
                fontsize=10)

    # Plot 2: All workers' performance distribution
    ax2 = axes[0, 1]
    all_week1 = df['Week_1'].values * 100
    all_week2 = df['Week_2'].values * 100

    ax2.scatter(all_week1, all_week2, alpha=0.6, c='blue', label='All Workers')
    coached_idx = [df.index.get_loc(w) for w in coached]
    ax2.scatter(all_week1[coached_idx], all_week2[coached_idx],
               c='red', s=100, marker='*', label='"Coached" Workers', zorder=5)

    # Add reference lines
    ax2.axhline(y=5, color='gray', linestyle='--', alpha=0.5)
    ax2.axvline(x=5, color='gray', linestyle='--', alpha=0.5)
    ax2.plot([0, 15], [0, 15], 'k--', alpha=0.3, label='No Change Line')

    ax2.set_xlabel('Week 1 Defect Rate (%)')
    ax2.set_ylabel('Week 2 Defect Rate (%)')
    ax2.set_title('Week 1 vs Week 2: All Workers\n(Red stars = "Coached" workers)')
    ax2.legend()
    ax2.set_xlim(0, 15)
    ax2.set_ylim(0, 15)

    # Plot 3: 1000 Simulations - How often does "coaching" appear to work?
    ax3 = axes[1, 0]
    ax3.hist(sim_results['pct_improvement'], bins=30, color='steelblue', edgecolor='black', alpha=0.7)
    ax3.axvline(x=0, color='red', linestyle='--', linewidth=2, label='No Improvement')
    ax3.axvline(x=sim_results['pct_improvement'].mean(), color='green', linestyle='-',
               linewidth=2, label=f'Mean: {sim_results["pct_improvement"].mean():.1f}%')

    success_rate = sim_results['showed_improvement'].mean() * 100
    ax3.set_xlabel('Apparent Improvement (%)')
    ax3.set_ylabel('Frequency')
    ax3.set_title(f'1000 Simulations: "Coaching" Appears to Work {success_rate:.0f}% of the Time\n(With ZERO actual intervention!)')
    ax3.legend()

    # Plot 4: The key insight - regression explained
    ax4 = axes[1, 1]

    # Show percentile-based analysis
    percentiles = np.percentile(df['Week_1'], [0, 20, 40, 60, 80, 100])
    groups = ['Bottom 20%', '20-40%', '40-60%', '60-80%', 'Top 20%']

    week1_means = []
    week2_means = []

    for i in range(5):
        mask = (df['Week_1'] >= percentiles[i]) & (df['Week_1'] < percentiles[i+1])
        if i == 4:  # Include the maximum value in the top group
            mask = (df['Week_1'] >= percentiles[i]) & (df['Week_1'] <= percentiles[i+1])
        week1_means.append(df.loc[mask, 'Week_1'].mean() * 100)
        week2_means.append(df.loc[mask, 'Week_2'].mean() * 100)

    x = range(5)
    ax4.bar([i - 0.2 for i in x], week1_means, 0.4, label='Week 1', color='#3498db', alpha=0.8)
    ax4.bar([i + 0.2 for i in x], week2_means, 0.4, label='Week 2', color='#e67e22', alpha=0.8)
    ax4.axhline(y=5, color='gray', linestyle='--', alpha=0.5, label='True Average')
    ax4.set_xticks(x)
    ax4.set_xticklabels(groups, rotation=15)
    ax4.set_xlabel('Week 1 Performance Group')
    ax4.set_ylabel('Defect Rate (%)')
    ax4.set_title('Regression to the Mean: ALL Groups Move Toward Average\n(Worst improve, Best decline)')
    ax4.legend()

    plt.tight_layout()
    plt.savefig('regression_to_mean_visualization.png', dpi=150, bbox_inches='tight')
    plt.close()

    print("\nVisualization saved to: regression_to_mean_visualization.png")


def print_report(analysis: dict, sim_results: pd.DataFrame):
    """Print a detailed analysis report."""

    print("\n" + "="*70)
    print("REGRESSION TO THE MEAN: THE COACHING ILLUSION")
    print("="*70)

    print("\n--- SINGLE SIMULATION RESULTS ---\n")
    print(f"Workers selected for 'coaching' (highest Week 1 defect rates):")
    for w in analysis['coached_workers']:
        print(f"  - {w}")

    print(f"\n'Coached' Group Performance:")
    print(f"  Week 1 (before 'coaching'): {analysis['coached_before']*100:.2f}% defect rate")
    print(f"  Week 2 (after 'coaching'):  {analysis['coached_after']*100:.2f}% defect rate")
    print(f"  Improvement:                {analysis['improvement']*100:.2f} percentage points")
    print(f"  Percent Reduction:          {analysis['pct_improvement']:.1f}%")

    print(f"\nNon-Coached Group Performance:")
    print(f"  Week 1: {analysis['non_coached_before']*100:.2f}% defect rate")
    print(f"  Week 2: {analysis['non_coached_after']*100:.2f}% defect rate")
    print(f"  Change: {analysis['non_coached_change']*100:.2f} percentage points")

    print("\n--- 1000 SIMULATION RESULTS ---\n")
    print(f"Times 'coaching' appeared to work: {sim_results['showed_improvement'].sum()}/1000 ({sim_results['showed_improvement'].mean()*100:.1f}%)")
    print(f"Average 'improvement' seen:        {sim_results['pct_improvement'].mean():.1f}%")
    print(f"Improvement range:                 {sim_results['pct_improvement'].min():.1f}% to {sim_results['pct_improvement'].max():.1f}%")

    print("\n--- THE TRUTH ---\n")
    print("Remember: In this simulation, ALL workers have IDENTICAL skill levels.")
    print("The differences are PURELY random (batch difficulty, measurement error, etc.)")
    print("There is NO coaching. There is NO intervention. There is NO skill difference.")
    print("\nYet 'coaching' appears to work the vast majority of the time.")
    print("This is REGRESSION TO THE MEAN - a mathematical certainty, not proof of effectiveness.")

    print("\n" + "="*70)
    print("IMPLICATIONS FOR YOUR WORKPLACE")
    print("="*70)
    print("""
1. Selecting workers with extreme performance (good or bad) and then
   measuring them again will ALWAYS show regression to the mean.

2. To prove coaching actually works, you need a CONTROL GROUP:
   - Randomly assign workers to coaching vs. no coaching
   - Compare improvement between groups
   - Only the DIFFERENCE proves coaching effectiveness

3. If you don't use a control group, you cannot distinguish between:
   - Real improvement from coaching
   - Statistical regression to the mean
   - Other confounding factors

4. The manager who "coached" the worst performers and saw improvement
   would see the SAME improvement if they had done nothing at all.

5. Similarly, the manager who praised top performers and saw them decline
   would see the SAME decline even without the praise.
""")


def main():
    """Run the full demonstration."""

    print("\n" + "="*70)
    print("REGRESSION TO THE MEAN SIMULATION")
    print("Demonstrating the Coaching Illusion")
    print("="*70)

    # Generate one set of data for detailed analysis
    print("\nGenerating simulated worker data...")
    np.random.seed(42)  # For reproducibility
    df = simulate_worker_performance(n_workers=50, n_weeks=10)

    print(f"\nSimulated {len(df)} workers over {len(df.columns)} weeks")
    print(f"True defect rate for ALL workers: 5% (identical skill)")
    print(f"Observed range in Week 1: {df['Week_1'].min()*100:.2f}% - {df['Week_1'].max()*100:.2f}%")

    # Analyze "coaching" effect
    print("\nAnalyzing 'coaching' effect...")
    analysis = analyze_coaching_effect(df, 'Week_1', 'Week_2', n_coached=5)

    # Run many simulations
    print("\nRunning 1000 simulations to prove this happens consistently...")
    sim_results = run_multiple_simulations(n_simulations=1000)

    # Print detailed report
    print_report(analysis, sim_results)

    # Create visualizations
    print("\nGenerating visualizations...")
    create_visualizations(df, analysis, sim_results)

    # Save data for further analysis
    df.to_csv('simulated_worker_data.csv')
    sim_results.to_csv('simulation_results.csv', index=False)
    print("\nData saved to: simulated_worker_data.csv and simulation_results.csv")

    return df, analysis, sim_results


if __name__ == "__main__":
    df, analysis, sim_results = main()
