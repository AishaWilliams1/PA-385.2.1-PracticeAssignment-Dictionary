import json
import sys
from pathlib import Path
from datetime import datetime


# In-memory "database":
# {
#   "Movie Title": {
#       "genre": "Action",
#       "director": "Name",
#       "release_date": "YYYY-MM-DD",
#       "actors": ["A", "B", "C"]
#   },
#   ...
# }
movie_database = {}


def _input_nonempty(prompt: str) -> str:
    """Keep asking until user enters a non-empty string."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Please enter a value (cannot be blank).")


def _input_date(prompt: str) -> str:
    """Require a date in YYYY-MM-DD format."""
    while True:
        s = _input_nonempty(prompt)
        try:
            datetime.strptime(s, "%Y-%m-%d")
            return s
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD (example: 2024-07-15).")


def _parse_actors(raw: str) -> list[str]:
    """
    Accepts:
      - "Tom Hanks, Meg Ryan"
      - "Tom Hanks,  Meg Ryan"
    Returns cleaned list: ["Tom Hanks", "Meg Ryan"]
    """
    raw = raw.strip()
    if not raw:
        return []
    return [a.strip() for a in raw.split(",") if a.strip()]


def add_movie():
    title = _input_nonempty("Enter the movie title: ")

    if title in movie_database:
        print(f'"{title}" already exists. Use Edit to update it.')
        return

    genre = _input_nonempty("Enter the movie genre: ")
    director = _input_nonempty("Enter the name of the director: ")
    release_date = _input_date("Enter the release date (YYYY-MM-DD): ")
    actors_raw = input("Enter actor names (comma-separated): ")
    actors_list = _parse_actors(actors_raw)

    movie_database[title] = {
        "genre": genre,
        "director": director,
        "release_date": release_date,
        "actors": actors_list,
    }

    print(f'"{title}" has been added to the database.')


def edit_movie():
    title = _input_nonempty("Enter the movie title to edit: ")

    if title not in movie_database:
        print(f'"{title}" is not in the database.')
        return

    current = movie_database[title]
    print(f"\nCurrent information for '{title}':")
    print(json.dumps(current, indent=4))

    print("\nEnter new values, or press Enter to keep the current value.\n")

    new_title = input(f"Title [{title}]: ").strip()
    genre = input(f'Genre [{current["genre"]}]: ').strip()
    director = input(f'Director [{current["director"]}]: ').strip()
    release_date = input(f'Release Date [{current["release_date"]}]: ').strip()
    actors_raw = input(
        f'Actors (comma-separated) [{", ".join(current["actors"])}]: '
    ).strip()

    # Update fields
    if genre:
        current["genre"] = genre
    if director:
        current["director"] = director

    # Validate date if user entered a new one
    if release_date:
        try:
            datetime.strptime(release_date, "%Y-%m-%d")
            current["release_date"] = release_date
        except ValueError:
            print("Invalid date format. Keeping existing release date.")

    if actors_raw:
        current["actors"] = _parse_actors(actors_raw)

    # Rename title if needed (dictionary key change)
    if new_title and new_title != title:
        if new_title in movie_database:
            print(f'Cannot rename. "{new_title}" already exists.')
        else:
            movie_database[new_title] = movie_database.pop(title)
            print(f'Renamed "{title}" to "{new_title}".')
            title = new_title

    print(f'"{title}" has been updated.')


def delete_movie():
    title = _input_nonempty("Enter the movie title to delete: ")

    if title in movie_database:
        del movie_database[title]
        print(f'"{title}" has been deleted from the database.')
    else:
        print(f'"{title}" is not in the database.')


def view_all_movies():
    if not movie_database:
        print("No movies in the database yet.")
        return

    print("\nAll movies in the database:\n")
    for movie, info in movie_database.items():
        print(f"Movie: {movie}")
        print(json.dumps(info, indent=4))
        print("-" * 40)


def search_movies():
    """
    Search by substring match across:
      - title
      - genre
      - director
      - release_date
      - any actor name
    """
    if not movie_database:
        print("No movies in the database yet.")
        return

    criteria = _input_nonempty(
        "Enter search text (title/genre/director/date/actor): "
    ).lower()

    matches = []
    for title, info in movie_database.items():
        haystack = [
            title.lower(),
            info["genre"].lower(),
            info["director"].lower(),
            info["release_date"].lower(),
            " ".join(info["actors"]).lower(),
        ]
        if any(criteria in field for field in haystack):
            matches.append(title)

    if matches:
        print("\nMatches found:\n")
        for title in matches:
            print(f"Movie: {title}")
            print(json.dumps(movie_database[title], indent=4))
            print("-" * 40)
    else:
        print("No matches found.")


def save_data():
    filename = _input_nonempty("Enter filename to save to (example: movies.json): ")
    path = Path(filename)

    try:
        with path.open("w", encoding="utf-8") as f:
            json.dump(movie_database, f, indent=4)
        print(f"Data saved successfully to {path.resolve()}")
    except Exception as e:
        print(f"Error saving data: {e}")


def load_data():
    global movie_database

    filename = _input_nonempty("Enter filename to load from (example: movies.json): ")
    path = Path(filename)

    if not path.exists():
        print("That file does not exist.")
        return

    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict):
            print("Invalid file format: expected a JSON object (dictionary).")
            return

        # Light validation of each entry
        for title, info in data.items():
            if not isinstance(title, str) or not isinstance(info, dict):
                print("Invalid data structure in file.")
                return
            for key in ["genre", "director", "release_date", "actors"]:
                if key not in info:
                    print("Invalid data structure in file.")
                    return

        movie_database = data
        print(f"Data loaded successfully from {path.resolve()}")
    except json.JSONDecodeError:
        print("Error: file is not valid JSON.")
    except Exception as e:
        print(f"Error loading data: {e}")


def run_gui():
    import tkinter as tk
    from tkinter import messagebox, simpledialog, filedialog

    root = tk.Tk()
    root.title("Movie Database Management System")

    def refresh_list(items=None):
        listbox.delete(0, tk.END)
        titles = sorted(items if items is not None else movie_database.keys())
        for t in titles:
            listbox.insert(tk.END, t)

    def gui_add():
        title = simpledialog.askstring("Add Movie", "Title:")
        if not title:
            return
        title = title.strip()
        if not title:
            messagebox.showerror("Error", "Title cannot be blank.")
            return
        if title in movie_database:
            messagebox.showerror("Error", "That movie already exists.")
            return

        genre = (simpledialog.askstring("Add Movie", "Genre:") or "").strip()
        director = (simpledialog.askstring("Add Movie", "Director:") or "").strip()
        release_date = (
            simpledialog.askstring("Add Movie", "Release date (YYYY-MM-DD):") or ""
        ).strip()
        actors_raw = (
            simpledialog.askstring("Add Movie", "Actors (comma-separated):") or ""
        ).strip()

        if not genre or not director or not release_date:
            messagebox.showerror(
                "Error", "Genre/Director/Release date cannot be blank."
            )
            return

        try:
            datetime.strptime(release_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD.")
            return

        movie_database[title] = {
            "genre": genre,
            "director": director,
            "release_date": release_date,
            "actors": _parse_actors(actors_raw),
        }
        refresh_list()

    def selected_title():
        sel = listbox.curselection()
        if not sel:
            return None
        return listbox.get(sel[0])

    def gui_view():
        title = selected_title()
        if not title:
            messagebox.showinfo("View", "Select a movie first.")
            return
        info = movie_database.get(title, {})
        messagebox.showinfo(title, json.dumps(info, indent=4))

    def gui_delete():
        title = selected_title()
        if not title:
            messagebox.showinfo("Delete", "Select a movie first.")
            return
        if messagebox.askyesno("Confirm", f'Delete "{title}"?'):
            movie_database.pop(title, None)
            refresh_list()

    def gui_edit():
        old_title = selected_title()
        if not old_title:
            messagebox.showinfo("Edit", "Select a movie first.")
            return

        info = movie_database[old_title]

        new_title = (
            simpledialog.askstring("Edit Movie", f"Title ({old_title}):") or ""
        ).strip() or old_title
        genre = (
            simpledialog.askstring("Edit Movie", f"Genre ({info['genre']}):") or ""
        ).strip()
        director = (
            simpledialog.askstring("Edit Movie", f"Director ({info['director']}):")
            or ""
        ).strip()
        release_date = (
            simpledialog.askstring(
                "Edit Movie", f"Release date ({info['release_date']}):"
            )
            or ""
        ).strip()
        actors_raw = (
            simpledialog.askstring(
                "Edit Movie", f"Actors ({', '.join(info['actors'])}):"
            )
            or ""
        ).strip()

        if genre:
            info["genre"] = genre
        if director:
            info["director"] = director
        if actors_raw:
            info["actors"] = _parse_actors(actors_raw)

        if release_date:
            try:
                datetime.strptime(release_date, "%Y-%m-%d")
                info["release_date"] = release_date
            except ValueError:
                messagebox.showerror(
                    "Error", "Invalid date format. Keeping existing date."
                )

        # Rename key if needed
        if new_title != old_title:
            if new_title in movie_database:
                messagebox.showerror(
                    "Error", "New title already exists. Rename cancelled."
                )
            else:
                movie_database[new_title] = movie_database.pop(old_title)

        refresh_list()

    def gui_search():
        q = simpledialog.askstring(
            "Search", "Search text (title/genre/director/date/actor):"
        )
        if not q:
            return
        q = q.strip().lower()
        results = []
        for title, info in movie_database.items():
            haystack = [
                title.lower(),
                info["genre"].lower(),
                info["director"].lower(),
                info["release_date"].lower(),
                " ".join(info["actors"]).lower(),
            ]
            if any(q in field for field in haystack):
                results.append(title)
        refresh_list(results)

    def gui_save():
        path = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON files", "*.json")]
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(movie_database, f, indent=4)
            messagebox.showinfo("Saved", "Data saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Save failed: {e}")

    def gui_load():
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Invalid JSON format for this app.")
            movie_database.clear()
            movie_database.update(data)
            refresh_list()
            messagebox.showinfo("Loaded", "Data loaded successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Load failed: {e}")

    frame = tk.Frame(root, padx=10, pady=10)
    frame.pack(fill="both", expand=True)

    listbox = tk.Listbox(frame, width=55, height=15)
    listbox.grid(row=0, column=0, columnspan=3, sticky="nsew", pady=(0, 10))

    tk.Button(frame, text="Add", command=gui_add).grid(row=1, column=0, sticky="ew")
    tk.Button(frame, text="Edit", command=gui_edit).grid(row=1, column=1, sticky="ew")
    tk.Button(frame, text="Delete", command=gui_delete).grid(
        row=1, column=2, sticky="ew"
    )

    tk.Button(frame, text="View", command=gui_view).grid(row=2, column=0, sticky="ew")
    tk.Button(frame, text="Search", command=gui_search).grid(
        row=2, column=1, sticky="ew"
    )
    tk.Button(frame, text="Save", command=gui_save).grid(row=2, column=2, sticky="ew")

    tk.Button(frame, text="Load", command=gui_load).grid(
        row=3, column=0, columnspan=3, sticky="ew", pady=(6, 0)
    )

    frame.grid_rowconfigure(0, weight=1)
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_columnconfigure(1, weight=1)
    frame.grid_columnconfigure(2, weight=1)

    refresh_list()
    root.mainloop()


def main():
    while True:
        print("\n==== Movie Database Management System ====")
        print("1. Add a new movie")
        print("2. Edit an existing movie")
        print("3. Delete a movie")
        print("4. View all movies")
        print("5. Search movies")
        print("6. Save data to file")
        print("7. Load data from file")
        print("8. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_movie()
        elif choice == "2":
            edit_movie()
        elif choice == "3":
            delete_movie()
        elif choice == "4":
            view_all_movies()
        elif choice == "5":
            search_movies()
        elif choice == "6":
            save_data()
        elif choice == "7":
            load_data()
        elif choice == "8":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    if "--gui" in sys.argv:
        run_gui()
    else:
        main()
