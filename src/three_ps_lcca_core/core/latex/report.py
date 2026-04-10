import os
import re

class LatexReportGenerator:
    def __init__(self,debug_data):
        """
        Initialize the report generator with debug data.
        Args:
            debug_data (dict): content for the report
        Returns:

        """
        self.data = debug_data
        self.tex_document = []

    def _get_substitution(self, formula, inputs):
        """
        Substitute values in variables
        Args:
            formula (string): formula with variables
            inputs (dict): variables along with their numerical values

        Returns:
            ans (string): formula after substituting the variables
        """
        def replace(match):
            """
            Returns value to be substituted
            Args:
                match (re.match): matched regular expression

            Returns:
                val (string): x(multiply sign) or the variable

            """
            key = match.group(0)
            if key.lower() == 'x':
                return 'x'
            val = inputs.get(key, key)
            if isinstance(val, float):
                return f"{val:.2f}"
            return str(val)

        ans = re.sub(r'\b[a-zA-Z_]\w*\b', replace, formula)
        return ans

    def _get_inputs(self, formula):
        """
        Gets the variables used in formula
        Args:
            formula (string): the original formula

        Returns:
            clean_vars (list): list of variables used in the formula

        """
        variable_pattern = r'\b[a-zA-Z_]\w*\b'
        variables = re.findall(variable_pattern, formula)

        seen = set()
        clean_vars = []
        for v in variables:
            if v.lower() != 'x' and v not in seen:
                clean_vars.append(v)
                seen.add(v)

        return clean_vars

    def sanitize(self, text, name=False, title=False):
        """
        Make the text clean for use by latex
        Args:
            text (string): the original text
            name (bool): if true replace "_" with " "
            title (bool): if true capitalize each word of string

        Returns:
            text_str (string): cleaned text

        """
        if text is None:
            return ""
        if isinstance(text, float):
            text_str = f"{text:.2f}"
        else:
            text_str = str(text)
        text_str = text_str.replace('\\', '\\textbackslash ')
        text_str = text_str.replace('_', '\\_\\allowbreak ')
        text_str = text_str.replace('&', '\\&')
        text_str = text_str.replace('%', '\\%')
        text_str = text_str.replace('$', '\\$')

        if name:
            text_str = text_str.replace('\\_\\allowbreak ', ' ')
            if title:
                text_str = text_str.title()
            else:
                text_str = text_str.capitalize()

        return text_str

    def _build_preamble(self):
        """
        starts the latex document and imports packages
        Returns:

        """
        preamble = r"""\documentclass{article}
    \usepackage[utf8]{inputenc}
    \usepackage{geometry}
    \geometry{a4paper, margin=1in}
    \usepackage{amsmath}
    \usepackage{booktabs} 
    \usepackage{longtable}

    \title{Life Cycle Cost Analysis Report}
    \author{3psLCCA Engine}
    \date{\today}

    \begin{document}
    """
        self.tex_document.append(preamble)

    def _build_title_and_parameters(self):
        """
        Adds title to document and a table of project parameters
        Returns:
        """

        tex = [
            r"\maketitle",
            r"\vspace{2em}",
            r"\tableofcontents",
            r"\newpage"
        ]
        gen_params = self.data.get('inputs', {}).get('input_data', {}).get('general_parameters', {})

        required_parameters = [
            "service_life_years",
            "analysis_period_years",
            "discount_rate_percent",
            "inflation_rate_percent",
            "interest_rate_percent",
            "currency_conversion"
        ]

        tex.extend([
            r"\section{Project Parameters}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Parameter} & \textbf{Value} \\",
            r"\midrule"
        ])

        for param in required_parameters:
            val = gen_params.get(param,"N/A")
            clean_name = self.sanitize(param, name=True, title=True)
            clean_val = self.sanitize(val)
            tex.append(f"{clean_name} & {clean_val} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vfill",
            r"\newpage"
        ])

        self.tex_document.extend(tex)

    def _build_construction_cost_inputs(self):
        """
        makes table of construction costs inputs
        Returns:

        """
        construction_costs = self.data.get("inputs", {}).get("construction_costs", {})

        required_parameters = [
            "initial_construction_cost",
            "initial_carbon_emissions_cost",
            "superstructure_construction_cost",
            "total_scrap_value"
        ]

        tex = [
            r"\section{Construction Cost Inputs}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Parameter} & \textbf{Value} \\",
            r"\midrule"
        ]

        for param in required_parameters:
            val = construction_costs.get(param, "N/A")
            clean_name = self.sanitize(param, name=True, title=True)
            clean_val = self.sanitize(val)
            tex.append(f"{clean_name} & {clean_val} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vspace{2em}"
        ])

        self.tex_document.extend(tex)

    def _build_stage_1(self):
        """
        builds stage 1 ,initial cost breakdown
        Returns:
        """
        stage_1 = self.data.get("stage_1", {})
        if not stage_1:
            return

        # summary table
        tex = [
            r"\section{Initial Stage}",
            r"\subsection{Summary of Results}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Cost Component} & \textbf{Computed Value} \\",
            r"\midrule"
        ]

        formulae = stage_1.get("formulae", {})
        inputs = stage_1.get("inputs", {})
        computed = stage_1.get("computed_values", {})


        def get_auto_method_string(v_inputs):
            """
            gets one line explanation of formula
            Args:
                v_inputs: inputs for description
            Returns: string

            """
            if not v_inputs:
                return ""
            human_vars = [self.sanitize(k, name=True).lower() for k in v_inputs]
            if len(human_vars) > 1:
                ans = "Calculated based on " + ", ".join(human_vars[:-1]) + " and " + human_vars[-1]
            else:
                ans = "Calculated based on " + human_vars[0]
            return ans[0].upper() + ans[1:] + "."

        def get_english_inputs(formula_str, available_inputs):
            """
            Args:
                formula_str (string):
                available_inputs (list):

            Returns: list of inputs required out of the available inputs

            """
            desc = formula_str.lower()
            matched = []
            if "duration" in desc or "period" in desc:
                matched.extend(["duration_days", "construction_period_in_years", "time_for_construction_years"])
            if "road user" in desc:
                matched.append("daily_ruc")
            if "emission" in desc:
                matched.extend(["daily_emission", "daily_vehicular_emission_cost", "vehicular_emission_cost"])
            if "construction cost" in desc:
                matched.extend(["initial_construction_cost", "initial_cost_of_construction"])
            if "carbon" in desc:
                matched.append("initial_carbon_cost")

            for k in available_inputs.keys():
                clean_k = k.replace("_", " ").lower()
                if len(clean_k) > 4 and clean_k in desc and k not in matched:
                    matched.append(k)

            return list(dict.fromkeys([k for k in matched if k in available_inputs]))

        for key in formulae.keys():
            clean_key = self.sanitize(key, name=True, title=True)
            raw_val = self.get_robust_computed(key, formulae.get(key, ""), computed, inputs)
            clean_val = self.sanitize(raw_val)
            tex.append(f"{clean_key} & {clean_val} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vspace{2em}"
        ])

        #  Construction Costs
        tex.append(r"\subsection{Construction Costs}")
        const_keys = ["initial_construction_cost", "initial_material_carbon_emission_cost"]

        for f_key in const_keys:
            formula = formulae.get(f_key, "")
            if formula:
                clean_title = self.sanitize(f_key, name=True, title=True)

                raw_computed = self.get_robust_computed(f_key, formula, computed, inputs)
                computed_value = self.sanitize(raw_computed)

                tex.append(f"\\subsubsection{{{clean_title}}}")

                if self.is_english_description(formula):
                    clean_formula = self.sanitize(formula, name=True, title=False)
                    tex.append(f"\\textbf{{Method:}} {clean_formula} \\\\[1em]")

                    valid_inputs = get_english_inputs(formula, inputs)
                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for k in valid_inputs:
                            val = inputs.get(k, "N/A")
                            tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]")
                else:
                    clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")
                    raw_substituted = self._get_substitution(formula, inputs)
                    substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

                    inputs_list = self._get_inputs(formula)
                    valid_inputs = [k for k in inputs_list if k in inputs]

                    if valid_inputs:
                        auto_method = get_auto_method_string(valid_inputs)
                        tex.append(f"\\textbf{{Method:}} {auto_method} \\\\[1em]")

                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for k in valid_inputs:
                            val = inputs.get(k, "N/A")
                            tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(
                        f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

                    if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(computed_value).strip():
                        tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

                    tex.extend([
                        f"\\begin{{flushleft}} $\\displaystyle = {computed_value} $ \\end{{flushleft}}",
                        r"\vspace{0.5cm}",
                        f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]"
                    ])

        #  Road User Costs
        tex.append(r"\subsection{Road User Costs}")
        ruc_keys = ["initial_road_user_cost", "initial_vehicular_emission_cost"]
        ruc_breakdown = stage_1.get("road_user_cost_breakdown", {})

        ruc_inputs = inputs.copy()
        ruc_inputs.update(ruc_breakdown)

        for f_key in ruc_keys:
            formula = formulae.get(f_key, "")
            if formula:
                clean_title = self.sanitize(f_key, name=True, title=True)

                raw_computed = self.get_robust_computed(f_key, formula, computed, ruc_inputs)
                computed_value = self.sanitize(raw_computed)

                tex.append(f"\\subsubsection{{{clean_title}}}")

                if self.is_english_description(formula):
                    clean_formula = self.sanitize(formula, name=True, title=False)
                    tex.append(f"\\textbf{{Method:}} {clean_formula} \\\\[1em]")

                    valid_inputs = get_english_inputs(formula, ruc_inputs)

                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for k in valid_inputs:
                            val = ruc_inputs.get(k, "N/A")
                            tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]")
                else:
                    clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")
                    raw_substituted = self._get_substitution(formula, ruc_inputs)
                    substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

                    inputs_list = self._get_inputs(formula)
                    valid_inputs = [k for k in inputs_list if k in ruc_inputs]

                    if valid_inputs:
                        auto_method = get_auto_method_string(valid_inputs)
                        tex.append(f"\\textbf{{Method:}} {auto_method} \\\\[1em]")

                    if not valid_inputs and ruc_breakdown:
                        valid_inputs = get_english_inputs(formula, ruc_inputs)

                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for k in valid_inputs:
                            val = ruc_inputs.get(k, "N/A")
                            tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(
                        f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

                    if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(computed_value).strip():
                        tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

                    tex.extend([
                        f"\\begin{{flushleft}} $\\displaystyle = {computed_value} $ \\end{{flushleft}}",
                        r"\vspace{0.5cm}",
                        f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]"
                    ])

        # Time Cost of Loan
        loan_data = stage_1.get("total_time_cost_of_loan", {})
        if loan_data:
            tex.append(r"\subsection{Total Time Cost of Loan}")
            loan_formulae = loan_data.get("formulae", {})
            formula_key = "time_cost_of_loan"
            formula = loan_formulae.get(formula_key, "")

            if formula:
                loan_inputs = loan_data.get("inputs", {})
                loan_computed = loan_data.get("computed_values", {})

                clean_title = self.sanitize(formula_key, name=True, title=True)

                raw_computed = self.get_robust_computed(formula_key, formula, loan_computed, loan_inputs)
                computed_value = self.sanitize(raw_computed)

                tex.append(f"\\subsubsection{{{clean_title}}}")

                if self.is_english_description(formula):
                    clean_formula = self.sanitize(formula, name=True, title=False)
                    tex.append(f"\\textbf{{Method:}} {clean_formula} \\\\[1em]")

                    valid_inputs = get_english_inputs(formula, loan_inputs)

                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for k in valid_inputs:
                            val = loan_inputs.get(k, "N/A")
                            tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]")
                else:
                    clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")
                    raw_substituted = self._get_substitution(formula, loan_inputs)
                    substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

                    inputs_list = self._get_inputs(formula)
                    valid_inputs = [k for k in inputs_list if k in loan_inputs]

                    if valid_inputs:
                        auto_method = get_auto_method_string(valid_inputs)
                        tex.append(f"\\textbf{{Method:}} {auto_method} \\\\[1em]")

                    if valid_inputs:
                        tex.extend([
                            r"\textbf{Input Values:}",
                            r"\begin{itemize}"
                        ])
                        for key in valid_inputs:
                            val = loan_inputs.get(key, "N/A")
                            tex.append(f"    \\item {self.sanitize(key, name=True)}: {self.sanitize(val)}")
                        tex.extend([
                            r"\end{itemize}",
                            r"\vspace{0.5cm}"
                        ])

                    tex.append(
                        f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

                    if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(
                            computed_value).strip():
                        tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

                    tex.extend([
                        f"\\begin{{flushleft}} $\\displaystyle = {computed_value} $ \\end{{flushleft}}",
                        r"\vspace{0.5cm}",
                        f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]"
                    ])

        self.tex_document.extend(tex)

    def _build_component(self, title, component_data):
        """
        Args:
            title (string): key
            component_data (json): value
        Returns:
            latex code for component(subsection)
        """
        if not component_data:
            return []

        tex = []
        clean_section_title = self.sanitize(title, name=True, title=True)
        tex.append(f"\\subsection{{{clean_section_title}}}")

        breakdown = component_data.get("breakdown", {})
        if not breakdown:
            return tex

        formulae = breakdown.get("formulae", {})
        inputs = breakdown.get("inputs", {})
        computed = breakdown.get("computed_values", {})

        combined_inputs = {}

        for k, v in inputs.items():
            if isinstance(v, (int, float)): combined_inputs[k] = v
        for k, v in computed.items():
            if isinstance(v, (int, float)): combined_inputs[k] = v


        for k, v in breakdown.items():
            if isinstance(v, dict):
                if "total" in v:
                    combined_inputs[k.replace("_breakdown", "")] = v["total"]
                    combined_inputs[k] = v["total"]
                for sub_k, sub_v in v.items():
                    if isinstance(sub_v, (int, float)):
                        combined_inputs[sub_k] = sub_v

                def find_missing_var(data_dict, target):
                    if target in data_dict and isinstance(data_dict[target], (int, float)):
                        return data_dict[target]
                    for v in data_dict.values():
                        if isinstance(v, dict):
                            res = find_missing_var(v, target)
                            if res is not None:
                                return res
                    return None


                for formula in formulae.values():
                    if formula:
                        for req_var in self._get_inputs(formula):
                            if req_var not in combined_inputs:
                                local_found = False
                                for loc_k, loc_v in list(combined_inputs.items()):
                                    if req_var in loc_k and isinstance(loc_v, (int, float)):
                                        combined_inputs[req_var] = loc_v
                                        local_found = True
                                        break

                                if not local_found:
                                    found_val = find_missing_var(self.data, req_var)
                                    if found_val is not None:
                                        combined_inputs[req_var] = found_val


        def get_auto_method_string(v_inputs):
            if not v_inputs:
                return ""
            human_vars = [self.sanitize(k, name=True).lower() for k in v_inputs]
            if len(human_vars) > 1:
                ans = "Calculated based on " + ", ".join(human_vars[:-1]) + " and " + human_vars[-1]
            else:
                ans = "Calculated based on " + human_vars[0]
            return ans[0].upper() + ans[1:] + "."

        def get_english_inputs(formula_str, available_inputs, current_f_key):
            desc = formula_str.lower()
            matched = []

            def has_word(k_str, words):
                parts = k_str.lower().split('_')
                return any(w in parts for w in words)

            time_words = ["duration", "period", "days", "interval", "years", "time"]
            mentioned_time_words = [w for w in time_words if w in desc.split()]
            if mentioned_time_words:
                for k in available_inputs.keys():
                    if has_word(k, mentioned_time_words):
                        matched.append(k)

            if "road user" in desc or "ruc" in desc.split():
                for k in available_inputs.keys():
                    if has_word(k, ["ruc", "road", "user"]) or "road_user" in k:
                        matched.append(k)

            if "emission" in desc:
                for k in available_inputs.keys():
                    if has_word(k, ["emission", "emissions"]):
                        matched.append(k)

            if "construction cost" in desc:
                for k in available_inputs.keys():
                    if "construction_cost" in k or "cost_of_construction" in k:
                        matched.append(k)

            if "carbon" in desc:
                for k in available_inputs.keys():
                    if has_word(k, ["carbon"]):
                        matched.append(k)

            for k in available_inputs.keys():
                clean_k = k.replace("_", " ").lower()
                if len(clean_k) > 4 and clean_k in desc and k not in matched:
                    matched.append(k)

            final_inputs = []
            for k in matched:
                if k in available_inputs and k != current_f_key:
                    if current_f_key not in k and k not in current_f_key:
                        final_inputs.append(k)

            return list(dict.fromkeys(final_inputs))



        for f_key, formula in formulae.items():
            if not formula or f_key not in computed:
                continue

            clean_title = self.sanitize(f_key, name=True, title=True)
            raw_computed = self.get_robust_computed(f_key, formula, computed, combined_inputs)
            computed_value = self.sanitize(raw_computed)

            tex.append(f"\\subsubsection{{{clean_title}}}")

            if self.is_english_description(formula):
                clean_formula = self.sanitize(formula, name=True, title=False)
                tex.append(f"\\textbf{{Method:}} {clean_formula} \\\\[1em]")

                valid_inputs = get_english_inputs(formula, combined_inputs, f_key)

                if valid_inputs:
                    tex.extend([
                        r"\textbf{Input Values:}",
                        r"\begin{itemize}"
                    ])
                    for k in valid_inputs:
                        val = combined_inputs.get(k, "N/A")
                        tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                    tex.extend([
                        r"\end{itemize}",
                        r"\vspace{0.5cm}"
                    ])

                tex.append(f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]")
            else:
                clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ",r" \times ").replace(" ", r"\;")
                raw_substituted = self._get_substitution(formula, combined_inputs)
                substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

                inputs_list = self._get_inputs(formula)
                valid_inputs = [k for k in inputs_list if k in combined_inputs]

                if valid_inputs:
                    auto_method = get_auto_method_string(valid_inputs)
                    tex.append(f"\\textbf{{Method:}} {auto_method} \\\\[1em]")

                if valid_inputs:
                    tex.extend([
                        r"\textbf{Input Values:}",
                        r"\begin{itemize}"
                    ])
                    for k in valid_inputs:
                        val = combined_inputs.get(k, "N/A")
                        tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                    tex.extend([
                        r"\end{itemize}",
                        r"\vspace{0.5cm}"
                    ])

                tex.append(
                    f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

                if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(computed_value).strip():
                    tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

                tex.extend([
                    f"\\begin{{flushleft}} $\\displaystyle = {computed_value} $ \\end{{flushleft}}",
                    r"\vspace{0.5cm}",
                    f"\\textbf{{{clean_title} = {computed_value}}}\\\\[1em]"
                ])

        return tex

    def _build_use_stage_results(self):
        """
        builds stage 2 use stage breakdown
        Returns:
        """
        stage_2 = self.data.get("stage_2",{})
        if not stage_2:
            return
        # table
        tex = [
            r"\section{Use Stage}",
            r"\subsection{Summary of Results}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Cost Component} & \textbf{Computed Value} \\",
            r"\midrule"
        ]

        for title, key in stage_2.items():
            if isinstance(key, dict):
                for k, v in key.items():
                    if k.startswith("total_") and not isinstance(v, dict):
                        clean_name = self.sanitize(k, name=True)
                        clean_val = self.sanitize(v)
                        tex.append(f"{clean_name} & {clean_val} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vspace{1em}"
        ])


        for title, key_data in stage_2.items():
            if isinstance(key_data, dict) and "breakdown" in key_data:
                tex.extend(self._build_component(title, key_data))

        self.tex_document.extend(tex)

    def _build_stage_3_reconstruction(self):
        """
        builds stage 3 reconstruction stage breakdown
        Returns:
        """
        stage_3 = self.data.get("stage_3", {})
        if not stage_3:
            return

        tex = [
            r"\newpage",
            r"\section{Reconstruction Stage}",
        ]

        pwf_dict = stage_3.get("present_worth_factor_for_demolition", {})
        if pwf_dict:
            tex.extend([
                r"\subsection{Discounting Logic}",
                r"In Life Cycle Cost Analysis (LCCA), future expenditures cannot be directly added to current costs due to the time value of money. The Reconstruction Stage involves major capital outlays and road user disruptions occurring at specific intervals over the structure's service life. To ensure an equitable economic comparison, these future nominal costs must be converted to their equivalent Present Value. ",
                r"This conversion is achieved by applying a Single Payment Present Worth Factor (PWF) to all costs incurred during a given reconstruction cycle. The PWF is mathematically derived from the predetermined discount rate and the exact year the reconstruction takes place. By discounting these future costs back to the base year (Year 0), they can be accurately aggregated into the overall lifecycle economic model. The applied PWFs for scheduled reconstruction cycles are detailed in the summary table below.\\[1em]"
            ])

        tex.extend([
            r"\subsection{Summary of Results}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Cost Component / Parameter} & \textbf{Computed Value} \\",
            r"\midrule"
        ])

        for k, v in stage_3.items():
            if isinstance(v, (int, float)):
                clean_name = self.sanitize(k, name=True, title=True)
                clean_val = self.sanitize(v)
                tex.append(f"{clean_name} & {clean_val} \\\\")
            elif isinstance(v, dict) and "total" in v:
                clean_name = self.sanitize(k, name=True, title=True)
                clean_val = self.sanitize(v["total"])
                tex.append(f"{clean_name} & {clean_val} \\\\")
            elif k == "time_cost_of_loan" and "computed_values" in v:
                clean_name = "Time Cost Of Loan"
                clean_val = self.sanitize(v["computed_values"].get("time_cost_of_loan", "N/A"))
                tex.append(f"{clean_name} & {clean_val} \\\\")

        scrap = stage_3.get("total_scrap_value", {})
        if isinstance(scrap, dict) and "value" in scrap:
            val = scrap.get('value', 0.0)
            tex.append(f"Total Scrap Value & -{self.sanitize(val)} \\\\")

        if pwf_dict:
            tex.append(r"\midrule")
            for year, pwf in pwf_dict.items():
                clean_year = self.sanitize(year)
                clean_pwf = self.sanitize(pwf)
                tex.append(f"Present Worth Factor (Year {clean_year}) & {clean_pwf} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vspace{2em}"
        ])

        components_to_parse = [
            ("Demolition and Disposal Breakdown", "demolition_and_disposal_breakdown"),
            ("Reconstruction Costs Breakdown", "reconstruction_costs_breakdown"),
            ("Time Cost of Loan", "time_cost_of_loan")
        ]

        for display_title, dict_key in components_to_parse:
            block_data = stage_3.get(dict_key, {})
            if block_data:
                wrapped_data = {"breakdown": block_data}
                tex.extend(self._build_component(display_title, wrapped_data))


        if isinstance(scrap, dict) and "formula" in scrap:
            clean_title = "Total Scrap Value"
            formula = scrap.get("formula", "")
            computed_val = self.sanitize(scrap.get("value", "N/A"))

            demolition_data = stage_3.get("demolition_and_disposal_breakdown", {})
            combined_inputs = demolition_data.get("computed_values", {}).copy()

            try:
                global_scrap = self.data["inputs"]["construction_costs"]["total_scrap_value"]
                combined_inputs["total_scrap_cost"] = global_scrap
            except KeyError:
                pass

            tex.append(f"\\subsubsection{{{clean_title}}}")

            clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ",r" \times ").replace(" ", r"\;")
            raw_substituted = self._get_substitution(formula, combined_inputs)
            substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

            inputs_list = self._get_inputs(formula)
            valid_inputs = [k for k in inputs_list if k in combined_inputs]

            if valid_inputs:
                tex.extend([
                    r"\textbf{Input Values:}",
                    r"\begin{itemize}"
                ])
                for k in valid_inputs:
                    val = combined_inputs.get(k, "N/A")
                    tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                tex.extend([
                    r"\end{itemize}",
                    r"\vspace{0.5cm}"
                ])

            tex.append(
                f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

            if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(computed_val).strip():
                tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

            tex.extend([
                f"\\begin{{flushleft}} $\\displaystyle = {computed_val} $ \\end{{flushleft}}",
                r"\vspace{0.5cm}",
                f"\\textbf{{{clean_title} = {computed_val}}}\\\\[1em]"
            ])

            if "note" in scrap:
                clean_note = self.sanitize(scrap.get("note", ""))
                tex.append(f"\\textbf{{Note:}} \\textit{{{clean_note}}}\\\\[1em]")

        self.tex_document.extend(tex)

    def _build_stage_4_end_of_life(self):
        """
        builds stage 4 end of life
        Returns:
        """
        stage_4 = self.data.get("stage_4", {})
        if not stage_4:
            return

        tex = [
            r"\newpage",
            r"\section{End-of-Life Stage}",
        ]

        pwf_dict = stage_4.get("present_worth_factor_for_demolition", {})
        if pwf_dict:
            tex.extend([
                r"\subsection{End-of-Life Discounting Logic}",
                r"The End-of-Life Stage represents the final phase of the structure's lifecycle, encompassing demolition, site clearance, and the recovery of salvageable materials. Because these events occur decades into the future—at the absolute end of the designated analysis period—their nominal costs must be heavily discounted to reflect their true present economic impact. ",
                r"A terminal Present Worth Factor (PWF) is calculated for the final year of service and applied to all demolition, disposal, and environmental mitigation costs. Furthermore, the recovered scrap value of the structural materials is also discounted to its present value. Because scrap value represents a financial return at the end of the project, it acts as an economic benefit and is mathematically treated as a negative cost, thereby reducing the grand total of the lifecycle costs. The applied terminal PWF is detailed in the summary table below.\\[1em]"
            ])

        tex.extend([
            r"\subsection{Summary of Results}",
            r"\begin{center}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            r"\textbf{Cost Component / Parameter} & \textbf{Computed Value} \\",
            r"\midrule"
        ])

        for k, v in stage_4.items():
            if isinstance(v, (int, float)):
                clean_name = self.sanitize(k, name=True, title=True)
                clean_val = self.sanitize(v)
                tex.append(f"{clean_name} & {clean_val} \\\\")
            elif isinstance(v, dict) and "total" in v:
                clean_name = self.sanitize(k, name=True, title=True)
                clean_val = self.sanitize(v["total"])
                tex.append(f"{clean_name} & {clean_val} \\\\")
            elif k == "time_cost_of_loan" and "computed_values" in v:
                clean_name = "Time Cost Of Loan"
                clean_val = self.sanitize(v["computed_values"].get("time_cost_of_loan", "N/A"))
                tex.append(f"{clean_name} & {clean_val} \\\\")

        scrap = stage_4.get("total_scrap_value", {})
        if isinstance(scrap, dict) and "value" in scrap:
            val = scrap.get('value', 0.0)
            tex.append(f"Total Scrap Value & -{self.sanitize(val)} \\\\")

        if pwf_dict:
            tex.append(r"\midrule")
            for year, pwf in pwf_dict.items():
                clean_year = self.sanitize(year)
                clean_pwf = self.sanitize(pwf)
                tex.append(f"Present Worth Factor (Year {clean_year}) & {clean_pwf} \\\\")

        tex.extend([
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}",
            r"\vspace{2em}"
        ])


        demolition_data = stage_4.get("demolition_and_disposal_breakdown", {})
        if demolition_data:
            wrapped_data = {"breakdown": demolition_data}
            tex.extend(self._build_component("Demolition and Disposal", wrapped_data))


        if isinstance(scrap, dict) and "formula" in scrap:
            clean_title = "Total Scrap Value"
            formula = scrap.get("formula", "")
            computed_val = self.sanitize(scrap.get("value", "N/A"))

            combined_inputs = demolition_data.get("computed_values", {}).copy()

            try:
                global_scrap = self.data["inputs"]["construction_costs"]["total_scrap_value"]
                combined_inputs["total_scrap_cost"] = global_scrap
            except KeyError:
                pass

            tex.append(f"\\subsubsection{{{clean_title}}}")

            clean_formula = self.sanitize(formula, name=True, title=True).replace(" X ", r" \times ").replace(" x ",r" \times ").replace(" ", r"\;")
            raw_substituted = self._get_substitution(formula, combined_inputs)
            substituted_formula = self.sanitize(raw_substituted, name=True, title=True).replace(" X ",r" \times ").replace(" x ", r" \times ").replace(" ", r"\;")

            inputs_list = self._get_inputs(formula)
            valid_inputs = [k for k in inputs_list if k in combined_inputs]

            if valid_inputs:
                tex.extend([
                    r"\textbf{Input Values:}",
                    r"\begin{itemize}"
                ])
                for k in valid_inputs:
                    val = combined_inputs.get(k, "N/A")
                    tex.append(f"    \\item {self.sanitize(k, name=True)}: {self.sanitize(val)}")
                tex.extend([
                    r"\end{itemize}",
                    r"\vspace{0.5cm}"
                ])

            tex.append(
                f"\\begin{{flushleft}} $\\displaystyle \\text{{{clean_title}}} = {clean_formula} $ \\end{{flushleft}}")

            if valid_inputs and substituted_formula.strip() != clean_formula.strip() and substituted_formula.strip() != str(computed_val).strip():
                tex.append(f"\\begin{{flushleft}} $\\displaystyle = {substituted_formula} $ \\end{{flushleft}}")

            tex.extend([
                f"\\begin{{flushleft}} $\\displaystyle = {computed_val} $ \\end{{flushleft}}",
                r"\vspace{0.5cm}",
                f"\\textbf{{{clean_title} = {computed_val}}}\\\\[1em]"
            ])

            if "note" in scrap:
                clean_note = self.sanitize(scrap.get("note", ""))
                tex.append(f"\\textbf{{Note:}} \\textit{{{clean_note}}}\\\\[1em]")

        self.tex_document.extend(tex)

    def _build_final_summary(self):
        """
        Builds the final summary table
        """

        summary_outline = {
            "Initial Stage": {
                "source": "stage_1",
                "categories": {
                    "Economic": ["initial_construction_cost", "time_cost_of_loan"],
                    "Environmental": ["initial_material_carbon_emission_cost", "initial_vehicular_emission_cost"],
                    "Social": ["initial_road_user_cost"]
                }
            },
            "Use Stage": {
                "source": "stage_2",
                "categories": {
                    "Economic": ["routine_inspection_costs", "periodic_maintenance", "major_inspection_costs",
                                 "major_repair_cost", "replacement_costs_for_bearing_and_expansion_joint"],
                    "Environmental": ["periodic_carbon_costs", "major_repair_material_carbon_emission_costs",
                                      "major_repair_vehicular_emission_costs",
                                      "vehicular_emission_costs_for_replacement_of_bearing_and_expansion_joint"],
                    "Social": ["major_repair_road_user_costs",
                               "road_user_costs_for_replacement_of_bearing_and_expansion_joint"]
                }
            },
            "Reconstruction Stage": {
                "source": "stage_3",
                "categories": {
                    "Economic": ["total_demolition_and_disposal_costs", "cost_of_reconstruction_after_demolition",
                                 "total_scrap_value", "time_cost_of_loan"],
                    "Environmental": ["carbon_costs_demolition_and_disposal",
                                      "carbon_cost_of_reconstruction_after_demolition",
                                      "demolition_vehicular_emission_cost", "reconstruction_vehicular_emission_cost"],
                    "Social": ["ruc_demolition", "ruc_reconstruction"]
                }
            },
            "End-of-Life Stage": {
                "source": "stage_4",
                "categories": {
                    "Economic": ["total_demolition_and_disposal_costs", "total_scrap_value"],
                    "Environmental": ["carbon_costs_demolition_and_disposal", "demolition_vehicular_emission_cost"],
                    "Social": ["ruc_demolition"]
                }
            }
        }

        aliases = {
            "initial_construction_cost": ["initial_cost_of_construction"],
            "initial_material_carbon_emission_cost": ["cost_of_initial_carbon_emissions_in", "initial_carbon_cost"],
            "initial_vehicular_emission_cost": ["vehicular_emission_cost"],
            "initial_road_user_cost": ["road_user_cost", "total_road_user_cost"],
            "carbon_costs_demolition_and_disposal": ["total_demolition_and_disposal_carbon_costs",
                                                     "demolition_carbon_cost"],
            "routine_inspection_costs": ["total_routine_inspection_costs", "routine_inspection_cost"],
            "periodic_maintenance": ["total_periodic_maintenance_costs", "periodic_maintenance_cost",
                                     "periodic_maintenance_costs"],
            "major_inspection_costs": ["total_major_inspection_costs", "major_inspection_cost"],
            "major_repair_cost": ["total_major_repair_costs", "major_repair_costs"],
            "replacement_costs_for_bearing_and_expansion_joint": [
                "total_replacement_costs_for_bearing_and_expansion_joint"],
            "periodic_carbon_costs": ["total_periodic_carbon_costs", "periodic_carbon_cost"],
            "major_repair_material_carbon_emission_costs": ["total_major_repair_material_carbon_emission_costs",
                                                            "major_repair_material_carbon_emission_cost"],
            "major_repair_vehicular_emission_costs": ["total_major_repair_vehicular_emission_costs",
                                                      "major_repair_vehicular_emission_cost"],
            "vehicular_emission_costs_for_replacement_of_bearing_and_expansion_joint": [
                "vehicular_emission_cost_for_replacement_of_bearing_and_expansion_joint"],
            "major_repair_road_user_costs": ["total_major_repair_road_user_costs", "major_repair_road_user_cost"],
            "road_user_costs_for_replacement_of_bearing_and_expansion_joint": [
                "road_user_cost_for_replacement_of_bearing_and_expansion_joint"],
            "total_scrap_value": ["scrap_value", "total_scrap_cost"]
        }

        def extract_value(target_key, stage_dict):
            """

            Args:
                target_key(str): key to be extracted
                stage_dict:

            Returns:

            """
            search_keys = [target_key] + aliases.get(target_key, [])

            def _search(obj):
                """

                Args:
                    obj:

                Returns:

                """
                if isinstance(obj, dict):
                    for k in search_keys:
                        if k in obj and isinstance(obj[k], (int, float)):
                            return float(obj[k])
                    for k in search_keys:
                        if k in obj and isinstance(obj[k], dict):
                            if "total" in obj[k]: return float(obj[k]["total"])
                            if "value" in obj[k]: return float(obj[k]["value"])
                    if "time_cost_of_loan" in obj and isinstance(obj["time_cost_of_loan"], dict):
                        cv = obj["time_cost_of_loan"].get("computed_values", {})
                        if "time_cost_of_loan" in cv: return float(cv["time_cost_of_loan"])
                    for v in obj.values():
                        if isinstance(v, dict):
                            res = _search(v)
                            if res is not None: return res
                return None

            val = _search(stage_dict)
            if val is not None: return val

            val = _search(self.data)
            return val if val is not None else 0.0

        tex = [
            r"\newpage",
            r"\section{Grand Summary of Life Cycle Costs}",
            r"The following tables aggregate the total lifecycle costs computed across all four operational stages. ",
            r"The impacts have been rigorously categorized into \textbf{Economic}, \textbf{Environmental}, and \textbf{Social} factors to reflect a comprehensive Triple Bottom Line assessment. ",
            r"Note that any end-of-life or reconstruction scrap/salvage values have been applied as negative costs (economic benefits).\\[1em]"
        ]

        grand_total_lcca = 0.0

        for stage_name, stage_info in summary_outline.items():
            stage_dict = self.data.get(stage_info["source"], {})

            tex.extend([
                f"\\subsection*{{{stage_name}}}",
                r"\begin{center}",
                r"\renewcommand{\arraystretch}{1.3}",
                r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
                r"\toprule",
                r"\textbf{Category / Component} & \textbf{Computed Value} \\",
                r"\midrule"
            ])

            stage_total = 0.0

            for category, keys in stage_info["categories"].items():
                category_has_data = False
                category_lines = []

                for key in keys:
                    val = extract_value(key, stage_dict)
                    if val != 0.0:
                        category_has_data = True
                        clean_key_name = self.sanitize(key, name=True, title=True)


                        if "scrap" in key.lower():
                            category_lines.append(f"\\hspace{{0.5cm}} {clean_key_name} & -{val:,.2f} \\\\")
                            stage_total -= val
                        else:
                            category_lines.append(f"\\hspace{{0.5cm}} {clean_key_name} & {val:,.2f} \\\\")
                            stage_total += val

                if category_has_data:
                    tex.append(f"\\textbf{{\\textit{{{category}}}}} & \\\\")
                    tex.extend(category_lines)


            tex.extend([
                r"\midrule",
                f"\\textbf{{{stage_name} Subtotal}} & \\textbf{{{stage_total:,.2f}}} \\\\",
                r"\bottomrule",
                r"\end{tabular*}",
                r"\end{center}",
                r"\vspace{1em}"
            ])

            grand_total_lcca += stage_total

        tex.extend([
            r"\vfill",
            r"\begin{center}",
            r"\renewcommand{\arraystretch}{1.5}",
            r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lr@{}}",
            r"\toprule",
            f"\\Large \\textbf{{Grand Total Life Cycle Cost}} & \\Large \\textbf{{{grand_total_lcca:,.2f}}} \\\\",
            r"\bottomrule",
            r"\end{tabular*}",
            r"\end{center}"
        ])

        self.tex_document.extend(tex)

    def _build_footer(self):
        """
        closes/ends the latex document
        Returns:
        """
        self.tex_document.append(r"\end{document}")

    def generate(self):
        """
        joins all the sections of document in a single list
        Returns:

        """
        self._build_preamble()
        self._build_title_and_parameters()
        self._build_construction_cost_inputs()
        self._build_stage_1()
        self._build_use_stage_results()
        self._build_stage_3_reconstruction()
        self._build_stage_4_end_of_life()
        self._build_final_summary()
        self._build_footer()

        return "\n".join(self.tex_document)

    def save(self,latex_output_path=None):
        """
        saves the latex document at specified path
        Args:
            latex_output_path: file path to save the latex document
        Returns:

        """
        if latex_output_path is None:
            latex_output_path = os.path.join(os.getcwd(), "LCCA_Report.tex")

        content = self.generate()
        with open(latex_output_path,"w",encoding='utf-8') as f:
            f.write(content)

        print(f"LaTeX report successfully generated at: {latex_output_path}")

    @staticmethod
    def get_robust_computed(f_key, formula_str, comp_dict, inp_dict):
        """
        Gets value of f_key in first dictionary where it is found
        Args:
            f_key (string): key whose value is needed
            formula_str (dict): 1st dict
            comp_dict (dict): 2nd dict
            inp_dict (dict): 3rd dict

        Returns: value if found in any of the dictionary,else N/A

        """
        return comp_dict.get(f_key, inp_dict.get(f_key, inp_dict.get(formula_str, "N/A")))

    @staticmethod
    def is_english_description(form_str):
        """
        checks if string begins with the description
        Args:
            form_str (string):

        Returns:

        """
        return "calculated based on" in form_str.lower()
