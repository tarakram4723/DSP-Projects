import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

def read_data(file_path):
    file_extension = os.path.splitext(file_path)[1].lower()
    if file_extension == '.csv':
        df = pd.read_csv(file_path)
        df = df.dropna()
    elif file_extension in ['.xls', '.xlsx']:
        df = pd.read_excel(file_path)
        df = df.dropna()
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")
    return df

def detect_field_types(df):
    numeric_columns = df.select_dtypes(include=['number']).columns.tolist()
    categorical_columns = df.select_dtypes(exclude=['number']).columns.tolist()
    return numeric_columns, categorical_columns

def suggest_statistical_analysis(df):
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

def calculate_insights(df):
    insights = {}
    numeric_columns, categorical_columns = detect_field_types(df)
    
    for col in numeric_columns:
        insights[col] = {
            'Mean': round(df[col].mean(), 2),
            'Median': round(df[col].median(), 2),
            'Standard Deviation': round(df[col].std(), 2),
            'Min': df[col].min(),
            'Max': df[col].max()
        }

    for col in categorical_columns:
        insights[col] = {
            'Unique Values': df[col].nunique(),
            'Most Frequent Value': df[col].mode().iloc[0] if not df[col].mode().empty else None
        }
    
    return insights

def generate_graphs(df, pdf):
    numeric_columns, categorical_columns = detect_field_types(df)
    
    # Generate histograms for numeric columns
    for col in numeric_columns:
        plt.figure(figsize=(8, 6))
        sns.histplot(df[col].dropna(), kde=True, color='blue')
        plt.title(f'Histogram of {col}', fontsize=16)
        plt.xlabel(col, fontsize=14)
        plt.ylabel('Frequency', fontsize=14)
        plt.grid(True)
        plt.tight_layout()
        
        # Save with a unique name
        histogram_filename = f"histogram_{col}.png"
        plt.savefig(histogram_filename, bbox_inches='tight')
        plt.show()
        plt.close()
        
        # Add title and image to PDF for each graph
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(40, 800, f"Histogram of {col}")
        pdf.drawImage(histogram_filename, inch, 400, width=5 * inch, height=3 * inch)
        
        # Move to the next page for the next graph
        pdf.showPage()
        

    # Generate bar plots for categorical columns
    for col in categorical_columns:
        if df[col].nunique() < 20:
            plt.figure(figsize=(10, 6))
            sns.countplot(x=df[col], data=df, hue=col,palette='Set2',legend=False)
            plt.title(f'Bar Plot of {col}', fontsize=16)
            plt.ylabel(col, fontsize=14)
            plt.xlabel('Count', fontsize=14)
            plt.grid(True)
            plt.tight_layout()

            
            # Save with a unique name
            barplot_filename = f"barplot_{col}.png"
            plt.savefig(barplot_filename, bbox_inches='tight')
            plt.show()
            plt.close()
            
            # Add title and image to PDF for each graph
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(40, 800, f"Bar Plot of {col}")
            pdf.drawImage(barplot_filename, inch, 400, width=5 * inch, height=3 * inch)
            
            # Move to the next page for the next graph
            pdf.showPage()
            



def add_insights_to_pdf(pdf, insights):
    pdf.setFont("Helvetica", 12)
    for col, stats in insights.items():
        pdf.showPage()
        pdf.drawString(40, 800, f"Insights for {col}")
        y = 780
        for stat, value in stats.items():
            pdf.drawString(60, y, f"{stat}: {value}")
            y -= 20

def save_to_pdf(df):
    pdf = canvas.Canvas("output_analysis1.pdf", pagesize=A4)
    insights = calculate_insights(df)

    # Generate graphs and add insights to the PDF
    generate_graphs(df, pdf)
    add_insights_to_pdf(pdf, insights)
    pdf.save()

def main():
    file_path = input("Enter the path to a CSV or Excel file: ")
    df = read_data(file_path)
    
    print("Performing automatic analysis...")
    numeric_columns, categorical_columns = detect_field_types(df)
    print("\nCategorical Columns:", categorical_columns)
    print("Numerical Columns:", numeric_columns)
    
    analysis_suggestions = suggest_statistical_analysis(df)
    print("\nSuggested Analysis Methods:")
    for column, suggestion in analysis_suggestions.items():
        print(f"{column}: {suggestion}")
    
    save_to_pdf(df)
    print("\nAnalysis and graphs have been saved to 'output_analysis.pdf'.")

if __name__ == '__main__':
    main()
