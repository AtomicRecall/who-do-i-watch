"""Save the data the public website shows. Run this, then commit and push to update the site."""
import sources

if __name__ == "__main__":
    library = sources.Library()
    library.refresh()
    for problem in library.errors.values():
        print("Problem:", problem)
    print(f"Saved {sources.save_snapshot(library)} players to snapshot/. Commit and push to update the website.")
