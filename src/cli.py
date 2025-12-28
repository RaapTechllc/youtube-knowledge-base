"""YouTube Knowledge Base CLI.

Main command-line interface using Typer.
"""

import typer
from typing import Optional
from rich.console import Console

app = typer.Typer(
    name="yt-kb",
    help="YouTube Knowledge Base - Extract insights from YouTube transcripts",
    add_completion=False,
)

console = Console()


# ============================================================
# Channel Management
# ============================================================

channel_app = typer.Typer(help="Manage YouTube channels")
app.add_typer(channel_app, name="channel")


@channel_app.command("add")
def add_channel(
    youtube_id: str = typer.Argument(..., help="YouTube channel ID (UCxxxxxxx)"),
    name: str = typer.Option(..., "--name", help="Channel display name"),
    niche: str = typer.Option(..., "--niche", help="Niche (ai, business, etc.)"),
):
    """Add a YouTube channel to track."""
    from src.db import get_client

    try:
        supabase = get_client()

        # Get or create niche
        niche_response = supabase.table('niches').select('*').eq('name', niche).execute()
        if not niche_response.data:
            niche_response = supabase.table('niches').insert({'name': niche}).execute()

        niche_id = niche_response.data[0]['id']

        # Insert channel
        channel_response = supabase.table('channels').insert({
            'niche_id': niche_id,
            'name': name,
            'youtube_id': youtube_id,
            'youtube_url': f'https://youtube.com/channel/{youtube_id}',
            'active': True
        }).execute()

        console.print(f"[green]SUCCESS:[/green] Channel '{name}' added successfully!")
        console.print(f"  YouTube ID: {youtube_id}")
        console.print(f"  Niche: {niche}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@channel_app.command("list")
def list_channels(
    niche: Optional[str] = typer.Option(None, "--niche", help="Filter by niche"),
):
    """List all tracked channels."""
    from src.db import get_client
    from rich.table import Table

    try:
        supabase = get_client()

        # Query channels with niche information
        query = supabase.table('channels').select('*, niches(name)')

        # Filter by niche if specified
        if niche:
            # We need to filter after fetching due to Supabase join limitations
            response = query.execute()
            # Filter in Python
            channels = [c for c in response.data if c.get('niches', {}).get('name') == niche]
        else:
            response = query.execute()
            channels = response.data

        if not channels:
            console.print("No channels found.")
            return

        # Display in table
        table = Table(title="YouTube Channels")
        table.add_column("Name", style="cyan")
        table.add_column("Niche", style="magenta")
        table.add_column("Channel ID", style="yellow")
        table.add_column("Active", style="green")

        for channel in channels:
            table.add_row(
                channel['name'],
                channel.get('niches', {}).get('name', 'N/A'),
                channel['youtube_id'],
                "Yes" if channel['active'] else "No"
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Ingestion
# ============================================================

@app.command("ingest")
def ingest(
    days: Optional[int] = typer.Option(None, "--days", help="Ingest videos from last N days"),
    niche: Optional[str] = typer.Option(None, "--niche", help="Ingest all channels in niche"),
    channel: Optional[str] = typer.Option(None, "--channel", help="Ingest specific channel"),
    full: bool = typer.Option(False, "--full", help="Ingest full channel history"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without saving"),
):
    """Ingest YouTube videos and transcripts."""
    from src.ingest.pipeline import ingest_channel, ingest_niche

    try:
        # Validate: must specify either niche or channel
        if not channel and not niche:
            console.print("[red]Error:[/red] Must specify either --channel or --niche")
            raise typer.Exit(1)

        # Execute ingestion
        if channel:
            console.print(f"[cyan]Ingesting channel:[/cyan] {channel}")
            if dry_run:
                console.print("[yellow](Dry run mode - no data will be saved)[/yellow]")
            stats = ingest_channel(channel, days=days, full=full, dry_run=dry_run)
        else:
            console.print(f"[cyan]Ingesting niche:[/cyan] {niche}")
            if dry_run:
                console.print("[yellow](Dry run mode - no data will be saved)[/yellow]")
            stats = ingest_niche(niche, days=days or 10, dry_run=dry_run)

        # Display stats
        console.print(f"\n[green]SUCCESS: Ingestion complete![/green]")
        console.print(f"  Videos found: {stats['videos_found']}")
        console.print(f"  Transcripts OK: {stats['transcripts_ok']}")
        console.print(f"  Transcripts failed: {stats['transcripts_failed']}")
        console.print(f"  Videos stored: {stats['videos_stored']}")

        if 'channels_processed' in stats:
            console.print(f"  Channels processed: {stats['channels_processed']}")

    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Extraction
# ============================================================

@app.command("extract")
def extract(
    niche: Optional[str] = typer.Option(None, "--niche", help="Extract from niche"),
    video_id: Optional[str] = typer.Option(None, "--video-id", help="Extract from specific video"),
    limit: Optional[int] = typer.Option(None, "--limit", help="Max videos to process"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without saving"),
):
    """Extract insights from transcripts."""
    from src.extract.pipeline import extract_from_niche, extract_from_video

    try:
        if not niche and not video_id:
            console.print("[red]Error:[/red] Must specify either --niche or --video-id")
            raise typer.Exit(1)

        if niche:
            console.print(f"[cyan]Extracting from niche:[/cyan] {niche}")
            if dry_run:
                console.print("[yellow](Dry run mode - no data will be saved)[/yellow]")

            stats = extract_from_niche(niche, limit=limit, dry_run=dry_run)

            # Display stats
            console.print(f"\n[green]SUCCESS: Extraction complete![/green]")
            console.print(f"  Videos processed: {stats['videos_processed']}")
            console.print(f"  Nuggets extracted: {stats['nuggets_extracted']}")
            console.print(f"  Duplicates skipped: {stats['nuggets_dedupe']}")
            console.print(f"  Nuggets stored: {stats['nuggets_stored']}")

        else:
            console.print(f"[cyan]Extracting from video:[/cyan] {video_id}")
            if dry_run:
                console.print("[yellow](Dry run mode - no data will be saved)[/yellow]")

            stats = extract_from_video(video_id, dry_run=dry_run)

            console.print(f"\n[green]SUCCESS: Extraction complete![/green]")
            console.print(f"  Nuggets extracted: {stats['nuggets_extracted']}")
            console.print(f"  Nuggets stored: {stats['nuggets_stored']}")

    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Search
# ============================================================

@app.command("search")
def search(
    query: str = typer.Argument(..., help="Search query"),
    niche: Optional[str] = typer.Option(None, "--niche", help="Filter by niche"),
    category: Optional[str] = typer.Option(None, "--category", help="Filter by category"),
    creator: Optional[str] = typer.Option(None, "--creator", help="Filter by creator"),
    limit: int = typer.Option(10, "--limit", help="Maximum results"),
):
    """Search the knowledge base."""
    from src.search.hybrid import hybrid_search
    from rich.table import Table

    try:
        console.print(f"[cyan]Searching for:[/cyan] {query}")

        results = hybrid_search(query, niche=niche, category=category, creator=creator, limit=limit)

        if not results:
            console.print("No results found.")
            return

        # Display results in table
        table = Table(title=f"Search Results ({len(results)} found)")
        table.add_column("Score", style="yellow", width=8)
        table.add_column("Insight", style="cyan", width=60)
        table.add_column("Creator", style="magenta", width=20)
        table.add_column("A/C", style="green", width=6)

        for result in results:
            # Format actionability/credibility scores
            action_cred = f"{result.get('actionability_score', 0)}/{result.get('credibility_score', 0)}"

            # Truncate insight if too long
            insight = result.get('insight', '')
            if len(insight) > 80:
                insight = insight[:77] + "..."

            # Format score
            score = result.get('score', 0.0)

            table.add_row(
                f"{score:.3f}",
                insight,
                result.get('creator', 'Unknown'),
                action_cred
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Digest
# ============================================================

@app.command("digest")
def digest(
    niche: str = typer.Option("ai", "--niche", help="Niche for digest"),
    week: Optional[str] = typer.Option(None, "--week", help="Week start date (YYYY-MM-DD)"),
    preview: bool = typer.Option(False, "--preview", help="Preview without saving"),
):
    """Generate weekly newsletter digest."""
    from src.digest.generator import generate_digest
    from datetime import datetime
    from rich.markdown import Markdown

    try:
        # Parse week date if provided
        week_of = None
        if week:
            try:
                week_of = datetime.fromisoformat(week).date()
            except ValueError:
                console.print(f"[red]Error:[/red] Invalid date format. Use YYYY-MM-DD")
                raise typer.Exit(1)

        console.print(f"[cyan]Generating digest for:[/cyan] {niche}")
        if preview:
            console.print("[yellow](Preview mode - not saving to database)[/yellow]")

        # Generate digest
        result = generate_digest(niche=niche, week_of=week_of, preview=preview)

        # Display stats
        console.print(f"\n[green]SUCCESS: Digest generated![/green]")
        console.print(f"  Nuggets included: {result['nugget_count']}")
        if result['digest_id']:
            console.print(f"  Digest ID: {result['digest_id']}")

        # Display markdown content
        console.print("\n" + "="*80)
        # Print raw markdown instead of rendering (to avoid Unicode issues on Windows)
        print(result['content'])
        console.print("="*80 + "\n")

    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Claims Tracking (Phase 7.1)
# ============================================================

claims_app = typer.Typer(help="Track and analyze claims from creators")
app.add_typer(claims_app, name="claims")


@claims_app.command("extract")
def extract_claims(
    niche: Optional[str] = typer.Option(None, "--niche", help="Extract claims from niche"),
    creator: Optional[str] = typer.Option(None, "--creator", help="Extract from specific creator"),
    limit: int = typer.Option(50, "--limit", help="Max nuggets to process"),
):
    """Extract trackable claims from existing nuggets."""
    from src.claims.extractor import batch_extract_claims
    from src.claims.tracker import track_claim
    from src.db import get_client

    try:
        supabase = get_client()

        # Build query
        query = supabase.table('nuggets').select('*')

        if niche:
            niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
            if niche_response.data:
                query = query.eq('niche_id', niche_response.data[0]['id'])

        if creator:
            query = query.eq('creator', creator)

        query = query.limit(limit)

        response = query.execute()
        nuggets = response.data

        console.print(f"[cyan]Extracting claims from {len(nuggets)} nuggets...[/cyan]")

        # Extract claims
        results = batch_extract_claims(nuggets)

        # Track claims
        tracked_count = 0
        new_claims = 0

        for nugget_id, claims in results.items():
            nugget = next((n for n in nuggets if n['id'] == nugget_id), None)
            if not nugget:
                continue

            for claim in claims:
                result = track_claim(
                    statement=claim['statement'],
                    claim_type=claim['claim_type'],
                    category=claim['category'],
                    nugget_id=nugget_id,
                    video_id=nugget['video_id'],
                    confidence=claim['confidence']
                )

                tracked_count += 1
                if result['is_new']:
                    new_claims += 1

        console.print(f"\n[green]SUCCESS:[/green]")
        console.print(f"  Claims tracked: {tracked_count}")
        console.print(f"  New claims: {new_claims}")
        console.print(f"  Existing claims: {tracked_count - new_claims}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@claims_app.command("contradictions")
def find_claim_contradictions(
    category: Optional[str] = typer.Option(None, "--category", help="Filter by category"),
    creator: Optional[str] = typer.Option(None, "--creator", help="Filter by creator"),
):
    """Find contradicting claims across creators."""
    from src.claims.tracker import find_contradictions
    from rich.table import Table

    try:
        console.print("[cyan]Searching for contradictions...[/cyan]")

        contradictions = find_contradictions(category=category, creator=creator)

        if not contradictions:
            console.print("No contradictions found.")
            return

        # Display in table
        table = Table(title=f"Contradictions Found ({len(contradictions)})")
        table.add_column("Claim A", style="cyan", width=40)
        table.add_column("Claim B", style="yellow", width=40)
        table.add_column("Type", style="magenta", width=15)

        for c in contradictions[:20]:  # Show first 20
            claim_a = c['claim_a'][:60] + "..." if len(c['claim_a']) > 60 else c['claim_a']
            claim_b = c['claim_b'][:60] + "..." if len(c['claim_b']) > 60 else c['claim_b']

            table.add_row(
                claim_a,
                claim_b,
                c['contradiction_type']
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@claims_app.command("credibility")
def show_creator_credibility(
    creator: Optional[str] = typer.Argument(None, help="Creator name"),
    niche: Optional[str] = typer.Option(None, "--niche", help="Show top creators in niche"),
    limit: int = typer.Option(10, "--limit", help="Number of creators to show"),
):
    """Show creator credibility scores."""
    from src.claims.credibility import calculate_creator_credibility, get_top_credible_creators
    from rich.table import Table

    try:
        if creator:
            # Show specific creator
            console.print(f"[cyan]Calculating credibility for:[/cyan] {creator}")
            score = calculate_creator_credibility(creator)

            console.print(f"\n[green]{creator} Credibility Score: {score['credibility_score']}/100[/green]")
            console.print(f"  Total nuggets: {score['total_nuggets']}")
            console.print(f"  Total claims: {score['total_claims']}")
            console.print(f"  First-hand rate: {score['first_hand_rate']*100:.1f}%")
            console.print(f"  Avg credibility: {score['avg_credibility']}/10")
            console.print(f"  Contradictions: {score['contradictions']}")

        else:
            # Show top creators
            console.print(f"[cyan]Top {limit} Most Credible Creators[/cyan]")
            if niche:
                console.print(f"[cyan]Niche:[/cyan] {niche}")

            scores = get_top_credible_creators(niche=niche, limit=limit)

            table = Table(title=f"Creator Credibility Rankings")
            table.add_column("Rank", style="yellow", width=6)
            table.add_column("Creator", style="cyan", width=25)
            table.add_column("Score", style="green", width=8)
            table.add_column("Nuggets", style="magenta", width=10)
            table.add_column("Claims", style="blue", width=10)

            for i, score in enumerate(scores, 1):
                table.add_row(
                    f"#{i}",
                    score['creator'],
                    f"{score['credibility_score']}/100",
                    str(score['total_nuggets']),
                    str(score['total_claims'])
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Trends & Cross-Creator Insights (Phase 7.2)
# ============================================================

trends_app = typer.Typer(help="Trending topics and cross-creator insights")
app.add_typer(trends_app, name="trends")


@trends_app.command("topics")
def show_trending_topics(
    niche: Optional[str] = typer.Option(None, "--niche", help="Filter by niche"),
    days: int = typer.Option(7, "--days", help="Days to look back"),
    min_creators: int = typer.Option(2, "--min-creators", help="Min creators per topic"),
    limit: int = typer.Option(10, "--limit", help="Max topics to show"),
):
    """Show trending topics across creators."""
    from src.trends.detector import detect_trending_topics
    from rich.table import Table

    try:
        console.print(f"[cyan]Detecting trending topics (last {days} days)...[/cyan]")

        topics = detect_trending_topics(niche=niche, days=days, min_creators=min_creators, limit=limit)

        if not topics:
            console.print("No trending topics found.")
            return

        # Display in table
        table = Table(title=f"Trending Topics ({len(topics)} found)")
        table.add_column("Rank", style="yellow", width=6)
        table.add_column("Topic", style="cyan", width=30)
        table.add_column("Creators", style="magenta", width=10)
        table.add_column("Nuggets", style="blue", width=10)
        table.add_column("Score", style="green", width=8)

        for i, topic in enumerate(topics, 1):
            table.add_row(
                f"#{i}",
                topic['topic'][:30],
                str(topic['creator_count']),
                str(topic['nugget_count']),
                f"{topic['trend_score']:.1f}"
            )

        console.print(table)

        # Show sample insights for top topic
        if topics:
            top_topic = topics[0]
            console.print(f"\n[green]Top Topic: {top_topic['topic']}[/green]")
            console.print(f"  Discussed by: {', '.join(top_topic['creators'][:5])}")
            console.print(f"\n[cyan]Sample insights:[/cyan]")
            for insight in top_topic['sample_insights'][:3]:
                console.print(f"  - {insight[:80]}...")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@trends_app.command("keywords")
def show_trending_keywords(
    niche: Optional[str] = typer.Option(None, "--niche", help="Filter by niche"),
    days: int = typer.Option(7, "--days", help="Days to look back"),
    limit: int = typer.Option(20, "--limit", help="Max keywords to show"),
):
    """Show trending keywords."""
    from src.trends.detector import get_trending_keywords
    from rich.table import Table

    try:
        console.print(f"[cyan]Extracting trending keywords (last {days} days)...[/cyan]")

        keywords = get_trending_keywords(niche=niche, days=days, limit=limit)

        if not keywords:
            console.print("No keywords found.")
            return

        # Display in table
        table = Table(title=f"Trending Keywords ({len(keywords)} found)")
        table.add_column("Rank", style="yellow", width=6)
        table.add_column("Keyword", style="cyan", width=25)
        table.add_column("Frequency", style="green", width=12)

        for i, kw in enumerate(keywords, 1):
            table.add_row(
                f"#{i}",
                kw['keyword'],
                str(kw['frequency'])
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@trends_app.command("compare")
def compare_creators(
    creator_a: str = typer.Argument(..., help="First creator"),
    creator_b: str = typer.Argument(..., help="Second creator"),
):
    """Compare two creators' approaches."""
    from src.trends.analyzer import compare_creator_approaches

    try:
        console.print(f"[cyan]Comparing:[/cyan] {creator_a} vs {creator_b}")

        comparison = compare_creator_approaches(creator_a=creator_a, creator_b=creator_b)

        if 'error' in comparison:
            console.print(f"[red]Error:[/red] {comparison['error']}")
            return

        console.print(f"\n[green]Comparison Results:[/green]")
        console.print(f"\n[cyan]{creator_a}:[/cyan]")
        console.print(f"  Total nuggets: {comparison['nugget_count_a']}")
        console.print(f"  Style: {comparison['style_comparison'][creator_a]}")
        console.print(f"  First-hand rate: {comparison['first_hand_rate_a']*100:.0f}%")
        console.print(f"  Avg actionability: {comparison['avg_actionability_a']}/10")

        console.print(f"\n[cyan]{creator_b}:[/cyan]")
        console.print(f"  Total nuggets: {comparison['nugget_count_b']}")
        console.print(f"  Style: {comparison['style_comparison'][creator_b]}")
        console.print(f"  First-hand_rate: {comparison['first_hand_rate_b']*100:.0f}%")
        console.print(f"  Avg actionability: {comparison['avg_actionability_b']}/10")

        console.print(f"\n[yellow]Shared focus:[/yellow] {', '.join(comparison['shared_categories'])}")
        if comparison['unique_to_a']:
            console.print(f"[yellow]Unique to {creator_a}:[/yellow] {', '.join(comparison['unique_to_a'])}")
        if comparison['unique_to_b']:
            console.print(f"[yellow]Unique to {creator_b}:[/yellow] {', '.join(comparison['unique_to_b'])}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Multi-Niche Analytics (Phase 7.5)
# ============================================================

niche_app = typer.Typer(help="Multi-niche analytics and recommendations")
app.add_typer(niche_app, name="niche")


@niche_app.command("analyze")
def analyze_cross_niche(
    niches: Optional[str] = typer.Option(None, "--niches", help="Comma-separated niches to analyze"),
    min_overlap: int = typer.Option(2, "--min-overlap", help="Minimum niche overlap"),
):
    """Analyze insights across multiple niches."""
    from src.niches.analyzer import analyze_cross_niche_insights
    from rich.table import Table

    try:
        niche_list = niches.split(',') if niches else None

        console.print("[cyan]Analyzing cross-niche insights...[/cyan]")
        result = analyze_cross_niche_insights(niches=niche_list, min_overlap=min_overlap)

        if 'error' in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            return

        console.print(f"\n[green]Analyzed {result['niche_count']} niches[/green]")

        # Show shared categories
        if result['shared_categories']:
            table = Table(title="Shared Categories")
            table.add_column("Category", style="cyan")
            table.add_column("Niches", style="magenta")
            table.add_column("Overlap", style="green")

            for cat in result['shared_categories'][:10]:
                table.add_row(
                    cat['category'],
                    ', '.join(cat['niches']),
                    str(cat['overlap_count'])
                )

            console.print(table)

        # Show cross-pollination opportunities
        if result['cross_pollination_opportunities']:
            console.print("\n[yellow]Cross-Pollination Opportunities:[/yellow]")
            for opp in result['cross_pollination_opportunities'][:5]:
                console.print(f"\n  From: {opp['from_niche']}")
                console.print(f"  To: {', '.join(opp['applicable_to'])}")
                console.print(f"  Insight: {opp['insight']}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@niche_app.command("compare")
def compare_niches_cmd(
    niche_a: str = typer.Argument(..., help="First niche"),
    niche_b: str = typer.Argument(..., help="Second niche"),
):
    """Compare two niches."""
    from src.niches.analyzer import compare_niches
    from rich.table import Table

    try:
        console.print(f"[cyan]Comparing:[/cyan] {niche_a} vs {niche_b}")
        result = compare_niches(niche_a=niche_a, niche_b=niche_b)

        if 'error' in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            return

        # Show comparison
        table = Table(title="Niche Comparison")
        table.add_column("Metric", style="cyan")
        table.add_column(niche_a, style="magenta")
        table.add_column(niche_b, style="yellow")

        table.add_row("Nuggets", str(result['niche_a']['nugget_count']), str(result['niche_b']['nugget_count']))
        table.add_row("Creators", str(result['niche_a']['creator_count']), str(result['niche_b']['creator_count']))
        table.add_row("Avg Actionability", str(result['niche_a']['avg_actionability']), str(result['niche_b']['avg_actionability']))
        table.add_row("Avg Credibility", str(result['niche_a']['avg_credibility']), str(result['niche_b']['avg_credibility']))

        console.print(table)

        console.print(f"\n[green]Shared categories:[/green] {', '.join(result['similarities']['shared_categories'])}")
        console.print(f"[yellow]Unique to {niche_a}:[/yellow] {', '.join(result['differences']['unique_to_a'])}")
        console.print(f"[yellow]Unique to {niche_b}:[/yellow] {', '.join(result['differences']['unique_to_b'])}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@niche_app.command("recommend")
def recommend_niches_cmd(
    current: Optional[str] = typer.Option(None, "--current", help="Comma-separated current niches"),
    interests: Optional[str] = typer.Option(None, "--interests", help="Comma-separated interests"),
    limit: int = typer.Option(5, "--limit", help="Max recommendations"),
):
    """Get niche recommendations."""
    from src.niches.recommender import recommend_niches, get_niche_recommendations
    from rich.table import Table

    try:
        if interests:
            interest_list = [i.strip() for i in interests.split(',')]
            console.print(f"[cyan]Finding niches matching your interests...[/cyan]")
            recommendations = get_niche_recommendations(user_interests=interest_list)
        else:
            current_list = [n.strip() for n in current.split(',')] if current else None
            console.print("[cyan]Finding complementary niches...[/cyan]")
            recommendations = recommend_niches(current_niches=current_list, limit=limit)

        if not recommendations:
            console.print("No recommendations found.")
            return

        table = Table(title="Niche Recommendations")
        table.add_column("Niche", style="cyan")
        table.add_column("Name", style="magenta")
        table.add_column("Score", style="green")
        table.add_column("Reason", style="yellow")

        for rec in recommendations[:limit]:
            reason = rec.get('reasons', [''])[0] if rec.get('reasons') else rec.get('matching_areas', [''])[0] if rec.get('matching_areas') else ''
            score = rec.get('score', rec.get('relevance_score', 0))

            table.add_row(
                rec['niche'],
                rec['name'],
                f"{score:.1f}",
                reason[:50] + "..." if len(reason) > 50 else reason
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# API Server (Phase 7.3)
# ============================================================

@app.command("api")
def start_api_server(
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind to"),
    port: int = typer.Option(8000, "--port", help="Port to bind to"),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload"),
):
    """Start the REST API server."""
    try:
        import uvicorn
        from src.api.main import app as api_app

        console.print(f"[cyan]Starting API server on {host}:{port}...[/cyan]")
        console.print(f"[green]API docs available at:[/green] http://{host}:{port}/docs")

        if reload:
            console.print("[yellow]Auto-reload enabled[/yellow]")

        uvicorn.run(
            "src.api.main:app",
            host=host,
            port=port,
            reload=reload
        )

    except ImportError:
        console.print("[red]Error:[/red] uvicorn not installed. Install with: pip install uvicorn")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Pipeline
# ============================================================

@app.command("run")
def run_pipeline(
    niche: str = typer.Option(..., "--niche", help="Niche to process"),
    days: int = typer.Option(7, "--days", help="Days to look back"),
    skip_digest: bool = typer.Option(False, "--skip-digest", help="Skip digest generation"),
):
    """Run full pipeline: ingest → extract → (optional) digest."""
    from src.ingest.pipeline import ingest_niche
    from src.extract.pipeline import extract_from_niche
    from src.digest.generator import generate_digest

    console.print(f"[cyan]Starting full pipeline for niche:[/cyan] {niche}")
    console.print(f"[cyan]Days to look back:[/cyan] {days}")

    try:
        # Step 1: Ingest
        console.print("\n[yellow]Step 1/3: Ingesting videos...[/yellow]")
        ingest_stats = ingest_niche(niche, days=days)
        console.print(f"[green]✓[/green] Ingested {ingest_stats['videos_stored']} videos")

        # Step 2: Extract
        console.print("\n[yellow]Step 2/3: Extracting nuggets...[/yellow]")
        extract_stats = extract_from_niche(niche)
        console.print(f"[green]✓[/green] Extracted {extract_stats['nuggets_stored']} nuggets")

        # Step 3: Digest (optional)
        if not skip_digest:
            console.print("\n[yellow]Step 3/3: Generating digest...[/yellow]")
            digest_result = generate_digest(niche=niche, preview=False)
            console.print(f"[green]✓[/green] Generated digest with {digest_result['nugget_count']} nuggets")
        else:
            console.print("\n[yellow]Step 3/3: Skipped (--skip-digest)[/yellow]")

        # Summary
        console.print("\n[green]PIPELINE COMPLETE![/green]")
        console.print(f"  Videos ingested: {ingest_stats['videos_stored']}")
        console.print(f"  Nuggets extracted: {extract_stats['nuggets_stored']}")
        if not skip_digest:
            console.print(f"  Digest nuggets: {digest_result['nugget_count']}")

    except Exception as e:
        console.print(f"[red]Pipeline failed:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Utilities
# ============================================================

@app.command("status")
def status():
    """Show database stats and recent pipeline runs."""
    from src.db import get_client
    from rich.table import Table

    try:
        supabase = get_client()

        # Get nugget counts by niche
        nuggets_response = supabase.table('nuggets')\
            .select('niche_id, niches(name)')\
            .execute()

        # Count by niche
        niche_counts = {}
        for n in nuggets_response.data:
            niche_name = n.get('niches', {}).get('name', 'Unknown')
            niche_counts[niche_name] = niche_counts.get(niche_name, 0) + 1

        # Display niche stats
        table = Table(title="Nuggets by Niche")
        table.add_column("Niche", style="cyan")
        table.add_column("Count", style="green")

        for niche, count in sorted(niche_counts.items(), key=lambda x: x[1], reverse=True):
            table.add_row(niche, str(count))

        console.print(table)

        # Get video counts
        videos_response = supabase.table('videos').select('id, processed').execute()
        total_videos = len(videos_response.data)
        processed_videos = len([v for v in videos_response.data if v.get('processed')])

        console.print(f"\n[cyan]Videos:[/cyan] {total_videos} total, {processed_videos} processed")

        # Get recent pipeline runs
        runs_response = supabase.table('pipeline_runs')\
            .select('command, status, counts, started_at')\
            .order('started_at', desc=True)\
            .limit(5)\
            .execute()

        if runs_response.data:
            console.print("\n[cyan]Recent Pipeline Runs:[/cyan]")
            runs_table = Table()
            runs_table.add_column("Date", style="yellow")
            runs_table.add_column("Command", style="cyan")
            runs_table.add_column("Status", style="green")
            runs_table.add_column("Counts", style="magenta")

            for run in runs_response.data:
                from datetime import datetime
                created = datetime.fromisoformat(run['started_at'].replace('Z', '+00:00'))
                runs_table.add_row(
                    created.strftime('%Y-%m-%d %H:%M'),
                    run['command'],
                    run['status'],
                    str(run.get('counts', {}))
                )

            console.print(runs_table)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("validate")
def validate(
    video_id: str = typer.Option(..., "--video-id", help="Video UUID to validate"),
):
    """Check extraction quality for a specific video."""
    from src.db import get_client
    from rich.table import Table

    try:
        supabase = get_client()

        # Get video info
        video_response = supabase.table('videos')\
            .select('*, channels(name)')\
            .eq('id', video_id)\
            .execute()

        if not video_response.data:
            console.print(f"[red]Error:[/red] Video {video_id} not found")
            raise typer.Exit(1)

        video = video_response.data[0]

        # Display video info
        console.print(f"[cyan]Video:[/cyan] {video['title']}")
        console.print(f"[cyan]Channel:[/cyan] {video.get('channels', {}).get('name', 'Unknown')}")
        console.print(f"[cyan]Processed:[/cyan] {video['processed']}")
        console.print(f"[cyan]Transcript Status:[/cyan] {video.get('transcript_status', 'unknown')}")

        # Get nuggets for this video
        nuggets_response = supabase.table('nuggets')\
            .select('*')\
            .eq('video_id', video_id)\
            .execute()

        nuggets = nuggets_response.data

        if not nuggets:
            console.print("\n[yellow]No nuggets found for this video[/yellow]")
            return

        console.print(f"\n[green]Found {len(nuggets)} nuggets[/green]")

        # Display nuggets table
        table = Table(title="Extracted Nuggets")
        table.add_column("Insight", style="cyan", width=60)
        table.add_column("Category", style="magenta", width=12)
        table.add_column("A/C Scores", style="green", width=10)

        # Track low-quality nuggets
        low_quality = []

        for nugget in nuggets:
            action = nugget.get('actionability_score', 0)
            cred = nugget.get('credibility_score', 0)

            if action < 5 or cred < 5:
                low_quality.append(nugget)

            insight = nugget['insight']
            if len(insight) > 80:
                insight = insight[:77] + "..."

            table.add_row(
                insight,
                nugget.get('category', 'N/A'),
                f"{action}/{cred}"
            )

        console.print(table)

        # Highlight low-quality nuggets
        if low_quality:
            console.print(f"\n[yellow]⚠ Warning: {len(low_quality)} low-quality nuggets (scores < 5)[/yellow]")

        # Calculate average scores
        avg_action = sum(n.get('actionability_score', 0) for n in nuggets) / len(nuggets)
        avg_cred = sum(n.get('credibility_score', 0) for n in nuggets) / len(nuggets)

        console.print(f"\n[cyan]Average Actionability:[/cyan] {avg_action:.1f}/10")
        console.print(f"[cyan]Average Credibility:[/cyan] {avg_cred:.1f}/10")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# ============================================================
# Entry Point
# ============================================================

if __name__ == "__main__":
    app()
