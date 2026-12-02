import { Add, Visibility, VisibilityOff } from '@mui/icons-material';
import {
  Button,
  Chip,
  IconButton,
  InputAdornment,
  Select,
  Stack,
  TextField,
} from '@mui/material';
import { useEffect, useId, useState } from 'react';
import PropTypes from 'prop-types';
import TextFieldLabel from '&src/components/Label';
import { numberInputWithoutArrowsSX } from '&src/utils';
import { Box } from '@mui/system';

// ========== FormField ==========
export function FormField({
  id,
  label,
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  type = 'text',
  disabled,
  size = 'small',
  required,
  placeholder,
  view = false,
  ...rest
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      {view ? (
        <TextFieldLabel label={value} />
      ) : (
        <TextField
          id={fieldId}
          name={name}
          value={value}
          onBlur={onBlur}
          onChange={onChange}
          type={type}
          error={error !== undefined ? Boolean(error) : Boolean(helperText)}
          helperText={helperText}
          fullWidth
          disabled={Boolean(disabled)}
          size={size}
          placeholder={placeholder || (label ? `Enter ${label}` : '')}
          {...rest}
        />
      )}
    </>
  );
}

FormField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  type: PropTypes.string,
  disabled: PropTypes.bool,
  size: PropTypes.string,
  required: PropTypes.bool,
};

// ========== TextAreaField ==========
export function TextAreaField({
  id,
  label,
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  size = 'small',
  required,
  rows = 2,
  disabled,
  placeholder
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <TextField
        id={fieldId}
        autoComplete="off"
        disabled={Boolean(disabled)}
        name={name || fieldId}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        type="text"
        error={error !== undefined ? Boolean(error) : Boolean(helperText)}
        helperText={helperText}
        fullWidth
        multiline
        rows={rows}
        size={size}
        placeholder={placeholder || (label ? `Enter ${label}` : '')}
      />
    </>
  );
}

TextAreaField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  size: PropTypes.string,
  required: PropTypes.bool,
};

// ========== DateField ==========
export function DateField({
  id,
  label,
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  size = 'small',
  required,
  disabled,
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  const today = new Date().toISOString().split('T')[0];

  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <TextField
        id={fieldId}
        name={name}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        disabled={Boolean(disabled)}
        type="date"
        error={error !== undefined ? Boolean(error) : Boolean(helperText)}
        helperText={helperText}
        fullWidth
        size={size}
        inputProps={{ max: today }}
      />
    </>
  );
}

DateField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  size: PropTypes.string,
  required: PropTypes.bool,
  disabled: PropTypes.bool,
};

// ========== EmailField ==========
export function EmailField({
  id,
  label = 'Email',
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  required,
  size = 'small',
  disabled
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <TextField
        id={fieldId}
        disabled={Boolean(disabled)}
        name={name}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        type="email"
        autoComplete="email"
        error={error !== undefined ? Boolean(error) : Boolean(helperText)}
        helperText={helperText}
        fullWidth
        size={size}
        placeholder={`Enter ${label}`}
      />
    </>
  );
}

EmailField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  required: PropTypes.bool,
  size: PropTypes.string,
};

// ========== NumberField ==========
export function NumberField({
  id,
  label,
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  size = 'small',
  required,
  placeholder,
  InputProps,
  disabled
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <TextField
        id={fieldId}
        name={name}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        type="number"
        error={error !== undefined ? Boolean(error) : Boolean(helperText)}
        helperText={helperText}
        fullWidth
        disabled={Boolean(disabled)}
        size={size}
        placeholder={placeholder || (label ? `Enter ${label}` : '')}
        inputProps={{
          min: 0,
        }}
        InputProps={{
          sx: numberInputWithoutArrowsSX,
          ...InputProps
        }}
      />
    </>
  );
}

NumberField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  size: PropTypes.string,
  required: PropTypes.bool,
};

// ========== MobileNoField ==========
export function MobileNoField(props) {
  return (
    <NumberField {...props} />
  );
}

MobileNoField.propTypes = NumberField.propTypes;

// ========== Pass Field ==========
export function PasswordField({
  id,
  label = 'Password',
  name,
  value,
  onChange,
  onBlur,
  helperText,
  error,
  defaultValue,
  size = 'small',
  required,
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  const [showPassword, setShowPassword] = useState(false);
  const togglePasswordVisibility = () => setShowPassword(prev => !prev);

  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <TextField
        id={fieldId}
        name={name}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        type={showPassword ? 'text' : 'password'}
        error={error !== undefined ? Boolean(error) : Boolean(helperText)}
        helperText={helperText}
        defaultValue={defaultValue}
        fullWidth
        size={size}
        placeholder={`Enter ${label}`}
        inputProps={{ autoComplete: 'new-password' }}
        InputProps={{
          endAdornment: (
            <InputAdornment position="end">
              <IconButton onClick={togglePasswordVisibility} edge="end" aria-label="toggle password visibility">
                {showPassword ? <VisibilityOff /> : <Visibility />}
              </IconButton>
            </InputAdornment>
          ),
        }}
      />
    </>
  );
}

PasswordField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  error: PropTypes.bool,
  defaultValue: PropTypes.any,
  size: PropTypes.string,
  required: PropTypes.bool,
};

// ========== SelectField ==========
export function SelectField({
  id,
  label,
  name,
  value,
  onChange,
  onBlur,
  helperText,
  children,
  required,
  size = 'small',
}) {
  const autoId = useId();
  const fieldId = id || (name ? `${name}-${autoId}` : autoId);
  return (
    <>
      {label ? <TextFieldLabel label={label} required={required} /> : null}
      <Select
        id={fieldId}
        name={name}
        value={value}
        onBlur={onBlur}
        onChange={onChange}
        error={!!helperText}
        fullWidth
        size={size}
        displayEmpty
      >
        {children}
      </Select>
    </>
  );
}

SelectField.propTypes = {
  id: PropTypes.string,
  label: PropTypes.string,
  name: PropTypes.string.isRequired,
  value: PropTypes.any,
  onChange: PropTypes.func,
  onBlur: PropTypes.func,
  helperText: PropTypes.string,
  children: PropTypes.node.isRequired,
  required: PropTypes.bool,
  size: PropTypes.string,
};


export const ChipInput = ({ id, label = "Add Service", value = [], placeholder = "Enter service", onChange }) => {
  const autoId = useId();
  const fieldId = id || autoId;
  const [inputValue, setInputValue] = useState("");
  const [chips, setChips] = useState(value || []);
  const [services, setServices] = useState(value || []);

  // Sync state if `value` changes (important for edit mode)
  useEffect(() => {
    setChips(value || []);
    setServices(value || []);
  }, [value]);

  const handleAdd = () => {
    const trimmedValue = inputValue.trim();
    if (trimmedValue && !chips.includes(trimmedValue)) {
      const newChips = [...chips, trimmedValue];
      setChips(newChips);
      setServices(newChips);
      setInputValue("");
    }
  };

  const handleDelete = (chipToDelete) => {
    const newChips = chips.filter((chip) => chip !== chipToDelete);
    setChips(newChips);
    setServices(newChips);
    onChange?.(newChips);
  };

  // Notify parent of changes
  useEffect(() => {
    onChange?.(services);
  }, [services, onChange]);

  return (
    <Box>
      {label ? <TextFieldLabel label={label} /> : null}
      <Stack direction="row" spacing={1}>
        <TextField
          id={fieldId}
          name="chipInput"
          size="small"
          placeholder={placeholder}
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAdd()}
          fullWidth
        />
        <Button
          variant="contained"
          color="primary"
          onClick={handleAdd}
          startIcon={<Add />}
        >
          Add
        </Button>
      </Stack>

      <Stack direction="row" spacing={1} mt={2} flexWrap="wrap">
        {chips.map((chip, index) => (
          <Chip
            key={index}
            label={chip}
            onDelete={() => handleDelete(chip)}
            color="primary"
            variant="outlined"
          />
        ))}
      </Stack>
    </Box>
  );
};

export default FormField;
