import tkinter as tk
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText
import pandas as pd
import threading
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import queue
import seaborn as sns
from mpl_toolkits.mplot3d import Axes3D  

class DataAnalyzerApp:
    def __init__(self, master):
        self.master = master
        self.master.title("Data Analysis App")

        # Frame for file selection and action buttons
        self.entry_frame = tk.Frame(master)
        self.entry_frame.pack(fill=tk.X)

        # Button to select files
        self.select_button = tk.Button(self.entry_frame, text="Select Files", command=self.select_files)
        self.select_button.pack(side=tk.LEFT, padx=5, pady=5)

        # Button to analyze files
        self.analyze_button = tk.Button(self.entry_frame, text="Analyze Files", command=self.analyze_files)
        self.analyze_button.pack(side=tk.LEFT, padx=5, pady=5)

        # Create a horizontal PanedWindow for the tree view and the plot/error area
        self.paned_window = tk.PanedWindow(master, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True)

        # Treeview for file display
        self.tree = ttk.Treeview(self.paned_window)
        self.paned_window.add(self.tree)

        # Scrollbar for treeview
        self.tree_scroll = tk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Create a vertical PanedWindow for plots and error display
        self.plot_error_paned_window = tk.PanedWindow(self.paned_window, orient=tk.VERTICAL)
        self.paned_window.add(self.plot_error_paned_window)

        # Frame for plots
        self.plot_frame = tk.Frame(self.plot_error_paned_window, bg='lightgray', bd=2, relief=tk.SUNKEN)
        self.plot_error_paned_window.add(self.plot_frame)

        # Textbox for error messages
        self.error_display = ScrolledText(self.plot_error_paned_window, height=10, wrap=tk.WORD)
        self.plot_error_paned_window.add(self.error_display)

        # Queue for threading
        self.queue = queue.Queue()
        self.master.after(100, self.process_queue)

        # Bind double-click event on treeview
        self.tree.bind("<Double-1>", self.on_node_double_click)

        # Store the file paths associated with tree items
        self.file_paths = {}

    def select_files(self):
        filetypes = [
            ("CSV files", "*.csv"),
            ("Excel files", "*.xlsx")
            
        ]

        selected_files = filedialog.askopenfilenames(filetypes=filetypes)

        for file_path in selected_files:
            file_name = os.path.basename(file_path)
            self.tree.insert('', 'end', file_name, text=file_name)
            # Store the file path with the corresponding file name in the dictionary
            self.file_paths[file_name] = file_path

    def analyze_files(self):
        if not self.file_paths:
            self.queue.put(("", "No files selected for analysis."))
            return

        for file_name, file_path in self.file_paths.items():
            threading.Thread(target=self.analyze_file, args=(file_path, file_name)).start()

    def analyze_file(self, file_path, file_name):
        node = file_name
        print("Drag the above window to view the plots and visualisation.")
        try:
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            elif file_path.endswith('.xlsx'):
                df = pd.read_excel(file_path)
            else:
                raise ValueError("Unsupported file type.")

            shape_info = f"Shape: {df.shape}"
            self.queue.put((node, shape_info))

            column_info = {col: str(df[col].dtype) for col in df.columns}
            for col, dtype in column_info.items():
                self.queue.put((node, f"Column: {col}, Type: {dtype}"))

            # Detailed Column Statistics
            self.calculate_detailed_statistics(df, node)

            # Statistical Analysis Suggestions
            suggestions = self.suggest_statistical_analysis(df)
            for column, suggestion in suggestions.items():
                self.queue.put((node, f"Suggested analysis for {column}: {suggestion}"))

            # Plotting the data directly in the Tkinter window
            self.plot_data(df, node)

        except Exception as e:
            self.queue.put((node, f"Error: {str(e)}"))

    def suggest_statistical_analysis(self, df):
        suggestions = {}
        for column in df.columns:
            col_data = df[column]
            unique_values = col_data.nunique()

            if pd.api.types.is_numeric_dtype(col_data):
                if unique_values == 2:
                    suggestions[column] = "Binary Logistic Regression"
                else:
                    suggestions[column] = "Linear Regression"
            elif isinstance(col_data.dtype, pd.CategoricalDtype) or pd.api.types.is_object_dtype(col_data):
                if unique_values <= 10:
                    suggestions[column] = "Categorical Analysis (e.g., Decision Tree)"
                else:
                    suggestions[column] = "Cluster Analysis"

            elif pd.api.types.is_datetime64_any_dtype(col_data):
                suggestions[column] = "Time Series Analysis"

            elif pd.api.types.is_bool_dtype(col_data):
                suggestions[column] = "Binary Logistic Regression"

            else:
                suggestions[column] = "Descriptive Statistics (e.g., Mean, Median, Mode)"

        return suggestions

    def calculate_detailed_statistics(self, df, node):
        """ Calculate and display detailed statistics for numerical columns. """
        numerical_cols = df.select_dtypes(include=['float64', 'int64']).columns
        stats = df[numerical_cols].describe().T 

        for col in numerical_cols:
            mean = df[col].mean()
            median = df[col].median()
            mode = df[col].mode()[0] if not df[col].mode().empty else 'N/A'
            std_dev = df[col].std()
            self.queue.put((node, f"Statistics for {col}: Mean={mean:.2f}, Median={median:.2f}, Mode={mode}, Std Dev={std_dev:.2f}"))

    def plot_data(self, df, file_name):
    # Clear previous plots
        for widget in self.plot_frame.winfo_children():
            widget.destroy()

        try:
            # Check for numerical and categorical columns
            numerical_cols = df.select_dtypes(include=['float64', 'int64']).columns
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns

            # Define the plotting function to be executed in the main thread
            def create_plots():
                # Create a figure for plotting
                fig = plt.figure(figsize=(12, 12))
                fig.subplots_adjust(hspace=0.8, wspace=0.8)
                ax1 = fig.add_subplot(221) 

                # Histograms for numerical columns
                for i, col in enumerate(numerical_cols[:4]):  
                    sns.histplot(df[col], bins=30, kde=True, ax=ax1, color='blue', alpha=0.7)
                    ax1.set_title(f'Histogram of {col}')
                    ax1.set_xlabel(col)
                    ax1.set_ylabel('Frequency')

                ax2 = fig.add_subplot(222) 
                # 3D Scatter plot of the first three numerical columns if available
                if numerical_cols.size > 2:
                    ax2 = fig.add_subplot(222, projection='3d')  
                    ax2.scatter(df[numerical_cols[0]], df[numerical_cols[1]], df[numerical_cols[2]], color='green')
                    ax2.set_title('3D Scatter Plot')
                    ax2.set_xlabel(numerical_cols[0])
                    ax2.set_ylabel(numerical_cols[1])
                    ax2.set_zlabel(numerical_cols[2])

                ax3 = fig.add_subplot(223)  # 2x2 grid, 3rd subplot
                # Scatter plot of the first two numerical columns if available
                if numerical_cols.size > 1:
                    sns.scatterplot(x=df[numerical_cols[0]], y=df[numerical_cols[1]], ax=ax3, color='orange')
                    ax3.set_title(f'Scatter Plot of {numerical_cols[0]} vs {numerical_cols[1]}')
                    ax3.set_xlabel(numerical_cols[0])
                    ax3.set_ylabel(numerical_cols[1])

                # Bar plot if at least two numerical columns are available
                if numerical_cols.size > 2:
                    ax4 = fig.add_subplot(224) 
                    sns.countplot(x=df[col], data=df, hue=col, palette='Set2', legend=False)
                    ax4.set_title(f'Bar Plot of {numerical_cols[0]} vs {numerical_cols[1]}')
                    ax4.set_xlabel(numerical_cols[0])
                    ax4.set_ylabel(numerical_cols[1])

                # Display plots in the main thread
                canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
                canvas.draw()
                canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                plt.close(fig)  # Close the figure to free memory

            # Schedule the plotting to run in the main thread
            self.master.after(0, create_plots)  
        except Exception as e:
            self.queue.put((file_name, f"Error while plotting: {str(e)}"))



    def process_queue(self):
        while not self.queue.empty():
            node, message = self.queue.get()
            self.tree.insert(node, 'end', text=message)
            self.error_display.insert(tk.END, message + '\n')  

        self.master.after(100, self.process_queue)

    def on_node_double_click(self, event):
        """Handle double-click event on treeview items to analyze the selected file."""
        item = self.tree.selection()[0]
        file_name = self.tree.item(item)['text']
        
        # Fetch the file path from the mapping
        file_path = self.file_paths.get(file_name)
        
        if file_path:
            print(f"Double-clicked on {file_name}, starting analysis...")  
            # Trigger analysis on the double-clicked file
            threading.Thread(target=self.analyze_file, args=(file_path, file_name)).start()
        else:
            print(f"File path not found for {file_name}")

if __name__ == "__main__":
    root = tk.Tk()
    app = DataAnalyzerApp(root)
    root.mainloop()
