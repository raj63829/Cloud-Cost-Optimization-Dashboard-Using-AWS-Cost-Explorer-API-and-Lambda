"""Cost Optimization Recommendation Engine."""

from datetime import datetime, timedelta
from django.db.models import Sum, Avg
from dashboard.models import ServiceCost, CostOptimizationRecommendation
import logging

logger = logging.getLogger(__name__)


class CostOptimizer:
    """Generate cost optimization recommendations."""
    
    # Optimization rules and thresholds
    RECOMMENDATIONS = {
        'EC2': {
            'high_cost_threshold': 2000,
            'recommendations': [
                {
                    'title': 'Use Reserved Instances',
                    'description': 'EC2 instances can be 40-70% cheaper with Reserved Instances if you have predictable workloads.',
                    'potential_savings': 0.45,  # 45% savings
                    'difficulty': 'medium',
                },
                {
                    'title': 'Implement Auto-Scaling',
                    'description': 'Automatically scale instances based on demand to reduce idle capacity.',
                    'potential_savings': 0.20,
                    'difficulty': 'medium',
                },
                {
                    'title': 'Optimize Instance Types',
                    'description': 'Review and upgrade to newer, more cost-efficient instance types.',
                    'potential_savings': 0.25,
                    'difficulty': 'easy',
                },
            ]
        },
        'S3': {
            'high_cost_threshold': 500,
            'recommendations': [
                {
                    'title': 'Enable S3 Lifecycle Policies',
                    'description': 'Move old objects to cheaper storage classes (Glacier, Deep Archive).',
                    'potential_savings': 0.60,
                    'difficulty': 'easy',
                },
                {
                    'title': 'Implement S3 Intelligent-Tiering',
                    'description': 'Automatically move objects between access tiers based on usage patterns.',
                    'potential_savings': 0.40,
                    'difficulty': 'easy',
                },
                {
                    'title': 'Block Public Access & Enable Versioning Control',
                    'description': 'Reduce unnecessary data versioning and ensure proper access controls.',
                    'potential_savings': 0.15,
                    'difficulty': 'easy',
                },
            ]
        },
        'RDS': {
            'high_cost_threshold': 1500,
            'recommendations': [
                {
                    'title': 'Use RDS Reserved Instances',
                    'description': 'RDS Reserved Instances offer up to 55% discount for predictable workloads.',
                    'potential_savings': 0.50,
                    'difficulty': 'medium',
                },
                {
                    'title': 'Right-size Database Instances',
                    'description': 'Analyze CloudWatch metrics to use appropriate instance sizes.',
                    'potential_savings': 0.30,
                    'difficulty': 'medium',
                },
                {
                    'title': 'Enable Multi-AZ Only When Needed',
                    'description': 'Multi-AZ increases costs by ~100%, use only for critical databases.',
                    'potential_savings': 0.25,
                    'difficulty': 'hard',
                },
            ]
        },
        'Lambda': {
            'high_cost_threshold': 100,
            'recommendations': [
                {
                    'title': 'Optimize Memory Allocation',
                    'description': 'Right-size Lambda memory to balance cost and performance.',
                    'potential_savings': 0.20,
                    'difficulty': 'easy',
                },
                {
                    'title': 'Implement Caching',
                    'description': 'Cache frequently accessed data to reduce function invocations.',
                    'potential_savings': 0.35,
                    'difficulty': 'medium',
                },
            ]
        },
        'DynamoDB': {
            'high_cost_threshold': 800,
            'recommendations': [
                {
                    'title': 'Switch to On-Demand Billing',
                    'description': 'If traffic is unpredictable, on-demand might be cheaper.',
                    'potential_savings': 0.30,
                    'difficulty': 'easy',
                },
                {
                    'title': 'Enable DynamoDB Auto Scaling',
                    'description': 'Automatically adjust capacity based on actual usage.',
                    'potential_savings': 0.40,
                    'difficulty': 'medium',
                },
                {
                    'title': 'Compress Data & Optimize Attributes',
                    'description': 'Reduce storage and read/write capacity requirements.',
                    'potential_savings': 0.25,
                    'difficulty': 'medium',
                },
            ]
        },
        'CloudFront': {
            'high_cost_threshold': 400,
            'recommendations': [
                {
                    'title': 'Leverage CloudFront Caching',
                    'description': 'Increase TTL values and use cache headers effectively.',
                    'potential_savings': 0.30,
                    'difficulty': 'easy',
                },
                {
                    'title': 'Use Reserved Capacity',
                    'description': 'CloudFront Reserved Capacity offers savings for predictable traffic.',
                    'potential_savings': 0.25,
                    'difficulty': 'medium',
                },
            ]
        },
    }
    
    def __init__(self):
        """Initialize the cost optimizer."""
        pass
    
    def generate_recommendations(self, days=30):
        """
        Generate cost optimization recommendations based on current spending.
        
        Args:
            days: Number of days to analyze for recommendations
            
        Returns:
            List of recommendations
        """
        start_date = datetime.now().date() - timedelta(days=days)
        
        # Get service costs for the period
        service_costs = ServiceCost.objects.filter(
            date__gte=start_date
        ).values('service_name').annotate(
            total_cost=Sum('cost_amount')
        )
        
        recommendations = []
        
        for service_cost in service_costs:
            service_name = service_cost['service_name']
            total_cost = float(service_cost['total_cost'])
            
            if service_name in self.RECOMMENDATIONS:
                service_recs = self._generate_service_recommendations(
                    service_name,
                    total_cost,
                    days
                )
                recommendations.extend(service_recs)
        
        return recommendations
    
    def _generate_service_recommendations(self, service_name, total_cost, period_days):
        """Generate recommendations for a specific service."""
        service_config = self.RECOMMENDATIONS.get(service_name)
        if not service_config:
            return []
        
        recommendations = []
        threshold = service_config['high_cost_threshold']
        
        # Only generate recommendations if cost is above threshold
        if total_cost > threshold:
            for rec in service_config['recommendations']:
                estimated_savings = total_cost * rec['potential_savings']
                priority_score = self._calculate_priority_score(
                    estimated_savings,
                    rec['difficulty']
                )
                
                recommendation = {
                    'service_name': service_name,
                    'recommendation_title': rec['title'],
                    'description': rec['description'],
                    'estimated_savings': round(estimated_savings, 2),
                    'implementation_difficulty': rec['difficulty'],
                    'priority_score': priority_score,
                    'status': 'pending'
                }
                recommendations.append(recommendation)
        
        return recommendations
    
    def save_recommendations(self, recommendations):
        """
        Save recommendations to database.
        
        Args:
            recommendations: List of recommendation dictionaries
            
        Returns:
            Number of new recommendations saved
        """
        saved_count = 0
        
        for rec in recommendations:
            existing = CostOptimizationRecommendation.objects.filter(
                service_name=rec['service_name'],
                recommendation_title=rec['recommendation_title'],
                status='pending'
            ).exists()
            
            if not existing:
                CostOptimizationRecommendation.objects.create(**rec)
                saved_count += 1
                logger.info(
                    f"Saved recommendation for {rec['service_name']}: {rec['recommendation_title']}"
                )
        
        return saved_count
    
    def get_top_recommendations(self, limit=10, status='pending'):
        """
        Get top recommendations by priority and estimated savings.
        
        Args:
            limit: Number of recommendations to return
            status: Filter by status (pending, implemented, dismissed)
            
        Returns:
            List of recommendations
        """
        recommendations = CostOptimizationRecommendation.objects.filter(
            status=status
        ).order_by('-priority_score', '-estimated_savings')[:limit]
        
        return recommendations
    
    def get_optimization_summary(self, days=30):
        """
        Get summary of optimization opportunities.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with optimization summary
        """
        recommendations = CostOptimizationRecommendation.objects.filter(
            status='pending'
        )
        
        total_potential_savings = recommendations.aggregate(
            Sum('estimated_savings')
        )['estimated_savings__sum'] or 0
        
        by_difficulty = {
            'easy': recommendations.filter(
                implementation_difficulty='easy'
            ).count(),
            'medium': recommendations.filter(
                implementation_difficulty='medium'
            ).count(),
            'hard': recommendations.filter(
                implementation_difficulty='hard'
            ).count(),
        }
        
        return {
            'total_recommendations': recommendations.count(),
            'total_potential_savings': round(float(total_potential_savings), 2),
            'monthly_savings_potential': round(
                float(total_potential_savings) / 30,
                2
            ),
            'by_difficulty': by_difficulty,
            'quick_wins': recommendations.filter(
                implementation_difficulty='easy'
            ).count(),
        }
    
    def implement_recommendation(self, recommendation_id):
        """
        Mark a recommendation as implemented.
        
        Args:
            recommendation_id: ID of the recommendation
            
        Returns:
            Updated recommendation
        """
        recommendation = CostOptimizationRecommendation.objects.get(
            id=recommendation_id
        )
        recommendation.status = 'implemented'
        recommendation.save()
        return recommendation
    
    def dismiss_recommendation(self, recommendation_id):
        """
        Mark a recommendation as dismissed.
        
        Args:
            recommendation_id: ID of the recommendation
            
        Returns:
            Updated recommendation
        """
        recommendation = CostOptimizationRecommendation.objects.get(
            id=recommendation_id
        )
        recommendation.status = 'dismissed'
        recommendation.save()
        return recommendation
    
    def _calculate_priority_score(self, estimated_savings, difficulty):
        """
        Calculate priority score for a recommendation.
        
        Args:
            estimated_savings: Potential savings amount
            difficulty: Implementation difficulty
            
        Returns:
            Priority score
        """
        difficulty_multiplier = {
            'easy': 3,
            'medium': 2,
            'hard': 1,
        }
        
        score = estimated_savings * difficulty_multiplier.get(difficulty, 1)
        return int(score)
