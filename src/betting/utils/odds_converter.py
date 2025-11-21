# Purpose: Utility functions for odds format conversions

def american_to_decimal(american_odds: float)  -> float:
    """
        Convert American Odds to decimal odds

        Args:
            american_odds: American format odds (e.g., -110, +150)

        Returns:
            Decimal odds (e.g., 1.91, 2.50)
    """
    if american_odds > 0:
        return (american_odds / 100) + 1
    else:
        return (100 / abs(american_odds)) + 1

def decimal_to_implied_prob(decimal_odds: float) -> float:
    """
        Convert decimal odds to implied probability

        Args:
            decimal_odds: Decimal format odds (e.g., 2.00)
        Returns:
            Implied probability (0-1)
    """
    return 1 / decimal_odds

def calculate_kelly_criterion(
    win_prob: float,
    decimal_odds: float,
    kelly_fraction: float = 0.25
) -> float:
    """
        Calculate Kelly Criterion bet size

        Kelly Criterion:
            f* = (bp - q) / b

            where:
                f* = fraction of bankrol to bet
                b = net odds received (decimal odds - 1)
                p = probability of winning
                q = probability of losing (1 - p)

        Args:
            win_prob: Estimated probability of winning (0-1)
            decimal_odds: Decimal odds from bookmaker
            Kelly_fraction: Fractional Kelly (default to 0.25 for quarter kelly)

        Return:
            Recommended bet size as percentage of bankroll (0-1)
    """
    b = decimal_odds - 1
    q = 1 - win_prob

    kelly = (win_prob * b - q) / b

    # apply fractional to kelly, ensure non negative
    return max(0, kelly * kelly_fraction)
