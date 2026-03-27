# PURPOSE: Kelly Criterion business logic
from typing import Dict, List
from .models.game import Game
from .models.bet import KellyBet
from ..utils.odds_converter import (
    american_to_decimal,
    decimal_to_implied_prob,
    calculate_kelly_criterion
)


class KellyCalculator:
    """Calculates optimal bet sizes using Kelly Criterion"""
    
    def __init__(self, kelly_fraction: float = 0.25):
        """
        Initialize Kelly Calculator
        
        Args:
            kelly_fraction: Fraction of Kelly to use (0-1)
        """
        self.kelly_fraction = kelly_fraction
    
    def calculate_true_probability(self, game) -> Dict[str, float]:
        """
        Estimate true win probability by removing vig from market odds
        
        Args:
            game: Game object with bookmaker odds
        
        Returns:
            Dict with 'home' and 'away' probabilities
        """
        home_probs = []
        away_probs = []
        
        for odds_data in game.bookmakers.values():
            home_decimal = american_to_decimal(odds_data.home_odds)
            away_decimal = american_to_decimal(odds_data.away_odds)
            
            home_probs.append(decimal_to_implied_prob(home_decimal))
            away_probs.append(decimal_to_implied_prob(away_decimal))
        
        # Average and normalize to remove vig
        avg_home = sum(home_probs) / len(home_probs)
        avg_away = sum(away_probs) / len(away_probs)
        total = avg_home + avg_away
        
        return {
            "home": avg_home / total,
            "away": avg_away / total
        }
    
    def find_best_bets(self, games: List, sport: str = None) -> List:
        """
        Find positive expected value bets using Kelly Criterion

        Args:
            games: List of Game objects
            sport: Sport label to stamp on each recommendation

        Returns:
            List of KellyBet recommendations sorted by EV
        """
        recommendations = []
        
        for game in games:
            if not game.bookmakers:
                continue
            
            true_probs = self.calculate_true_probability(game)
            
            # Check each bookmaker for positive EV opportunities
            for book_name, odds_data in game.bookmakers.items():
                # Check home team
                home_decimal = american_to_decimal(odds_data.home_odds)
                home_kelly = calculate_kelly_criterion(
                    true_probs["home"],
                    home_decimal,
                    self.kelly_fraction
                )

                if home_kelly > 0.01:  # Minimum 1% bet threshold
                    home_ev = (true_probs["home"] * home_decimal) - 1
                    recommendations.append(KellyBet(
                        game_id=game.game_id,
                        home_team=game.home_team,
                        away_team=game.away_team,
                        commence_time=game.commence_time,
                        recommended_team=game.home_team,
                        bookmaker=book_name,
                        odds=odds_data.home_odds,
                        win_probability=true_probs["home"],
                        kelly_fraction=self.kelly_fraction,
                        bet_size_pct=home_kelly * 100,
                        expected_value=home_ev * 100,
                        sport=sport
                    ))

                # Check away team
                away_decimal = american_to_decimal(odds_data.away_odds)
                away_kelly = calculate_kelly_criterion(
                    true_probs["away"],
                    away_decimal,
                    self.kelly_fraction
                )

                if away_kelly > 0.01:  # Minimum 1% bet threshold
                    away_ev = (true_probs["away"] * away_decimal) - 1
                    recommendations.append(KellyBet(
                        game_id=game.game_id,
                        home_team=game.home_team,
                        away_team=game.away_team,
                        commence_time=game.commence_time,
                        recommended_team=game.away_team,
                        bookmaker=book_name,
                        odds=odds_data.away_odds,
                        win_probability=true_probs["away"],
                        kelly_fraction=self.kelly_fraction,
                        bet_size_pct=away_kelly * 100,
                        expected_value=away_ev * 100,
                        sport=sport
                    ))
        
        # Sort by expected value (highest first)
        recommendations.sort(key=lambda x: x.expected_value, reverse=True)
        return recommendations
