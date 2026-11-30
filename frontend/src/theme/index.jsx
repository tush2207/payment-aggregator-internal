import { ThemeProvider as MuiThemeProvider, createTheme } from '@mui/material/styles';
import palette, { GRADIENTS, GOLD, NAVY, RED } from '&src/theme/palette';
import typography from '&src/theme/typography';
import shadows from '&src/theme/shadows';
import getComponentsOverride from '&src/theme/components';
import { CBI_THEME } from '&src/theme/cbiTableTheme';

export default function ThemeProvider({ children }) {
    const theme = createTheme({
        typography,
        palette,
        shape: { borderRadius: 10 },
        shadows,
        custom: {
            cbiTheme: CBI_THEME,
            gradients: GRADIENTS,
            navy: NAVY,
            red: RED,
            gold: GOLD,
        },
        components: getComponentsOverride(),
    });

    return <MuiThemeProvider theme={theme}>{children}</MuiThemeProvider>;
}